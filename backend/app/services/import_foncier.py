"""Import des classeurs de suivi foncier PAAEP.

Deux formats pris en charge (detection automatique des onglets) :
  * PAAEP_Suivi_Foncier_Sites_Parcelles_PAP.xlsx : Sites / Parcelles / PAP
  * PAAEP_Simulation_Fonciere_Mahajanga.xlsx     : Sites_MJG / Parcelles_MJG / PAP_MJG
Les referentiels (statut juridique -> nature -> circuit, etapes, vigilance) sont
deja charges par db/04_... et db/05_... ; l'import porte sur les donnees metier.
"""

from __future__ import annotations

import unicodedata
from datetime import date, datetime

from openpyxl import load_workbook
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..models import Dao, DocumentSource, Pap, ParcellePap, RefStatutJuridique, Site
from .duree import parse_duree_mois

# ---------------------------------------------------------------------------
# Utilitaires de lecture
# ---------------------------------------------------------------------------

def _norm(value) -> str:
    if value is None:
        return ""
    text = str(value).strip().lower()
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    return " ".join(text.split())


def _find_header_row(ws, keys: list[str], max_scan: int = 10) -> int | None:
    best, best_score = None, 0
    for idx, row in enumerate(ws.iter_rows(min_row=1, max_row=min(max_scan, ws.max_row), values_only=True)):
        cells = [_norm(c) for c in row]
        score = sum(1 for k in keys if any(k in c for c in cells))
        if score > best_score:
            best, best_score = idx, score
    return best if best_score and best_score >= max(2, len(keys) // 3) else None


def _header_index(ws, header_row: int) -> dict[str, int]:
    row = next(ws.iter_rows(min_row=header_row + 1, max_row=header_row + 1, values_only=True))
    return {_norm(c): i for i, c in enumerate(row) if c not in (None, "")}


def _pick(headers: dict[str, int], exact: list[str], contains: list[str] | None = None):
    for key in exact:
        nk = _norm(key)
        if nk in headers:
            return headers[nk]
    for key in (contains or []):
        nk = _norm(key)
        for hk, idx in headers.items():
            if nk in hk:
                return idx
    return None


def _val(row, idx):
    if idx is None or idx >= len(row):
        return None
    return row[idx]


def _to_date(value):
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    text = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(text[:10], fmt).date()
        except ValueError:
            continue
    return None


def _to_num(value):
    if value in (None, ""):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).replace("\u00a0", "").replace(" ", "").replace(",", ".")
    text = "".join(c for c in text if c.isdigit() or c in ".-")
    try:
        return float(text) if text not in ("", "-", ".") else None
    except ValueError:
        return None


def _to_str(value):
    if value in (None, ""):
        return None
    return str(value).strip()


def _iter_data(ws, header_row: int):
    for row in ws.iter_rows(min_row=header_row + 2, values_only=True):
        if row is None or all(c in (None, "") for c in row):
            continue
        yield row


# ---------------------------------------------------------------------------
# Upserts
# ---------------------------------------------------------------------------

def _get_or_create_site(db: Session, code: str | None, nom: str) -> Site:
    site = None
    if code:
        site = db.query(Site).filter(Site.code == code).first()
    if not site and nom:
        site = db.query(Site).filter(func.lower(Site.nom) == nom.lower()).first()
    if not site:
        site = Site(code=code, nom=nom or code or "Site sans nom")
        db.add(site)
        db.flush()
    return site


def _get_or_create_parcelle(db: Session, code: str | None, site_id: int | None) -> ParcellePap:
    parcelle = None
    if code:
        parcelle = db.query(ParcellePap).filter(ParcellePap.code_parcelle == code).first()
    if not parcelle:
        parcelle = ParcellePap(code_parcelle=code, site_id=site_id)
        db.add(parcelle)
        db.flush()
    if site_id and not parcelle.site_id:
        parcelle.site_id = site_id
    return parcelle


def _get_or_create_pap(db: Session, code: str | None, parcelle_id: int | None) -> Pap:
    pap = None
    if code:
        pap = db.query(Pap).filter(Pap.code_pap == code).first()
    if not pap:
        pap = Pap(code_pap=code, parcelle_id=parcelle_id, nom=code or "PAP sans nom")
        db.add(pap)
        db.flush()
    if parcelle_id and not pap.parcelle_id:
        pap.parcelle_id = parcelle_id
    return pap


# ---------------------------------------------------------------------------
# Import d'un onglet
# ---------------------------------------------------------------------------

SITE_KEYS = ["id site", "site / zone", "enjeu foncier", "date besoin", "observations"]
PARCELLE_KEYS = ["id parcelle", "id site", "statut juridique", "superficie projet", "circuit"]
PAP_KEYS = ["id pap", "id parcelle", "vulnerable", "indemnite", "observations"]
DAO_KEYS = ["step", "intitule du projet", "montant", "duree des travaux", "signature"]


def _import_sites(db: Session, ws, header_row: int, filename: str) -> int:
    h = _header_index(ws, header_row)
    i_code = _pick(h, ["id site"])
    i_nom = _pick(h, ["site / zone", "site/zone", "site"])
    i_composante = _pick(h, ["composante"])
    i_ouvrage = _pick(h, ["ouvrage"])
    i_enjeu = _pick(h, ["enjeu foncier"])
    i_besoin = _pick(h, ["date besoin liber"])
    i_pr = _pick(h, ["statut pr"])
    i_butoir = _pick(h, ["date butoir"])
    i_dup = _pick(h, ["dup (", "dup"])
    i_cess = _pick(h, ["cessibilite"])
    i_cae = _pick(h, ["cae ("])
    i_alerte = _pick(h, ["alerte"])
    i_resp = _pick(h, ["responsable"])
    i_obs = _pick(h, ["observations"])
    i_nbparc = _pick(h, ["nb parcelles"])
    i_surf = _pick(h, ["surface projet"])

    n = 0
    for row in _iter_data(ws, header_row):
        code = _to_str(_val(row, i_code))
        nom = _to_str(_val(row, i_nom))
        if not code and not nom:
            continue
        site = _get_or_create_site(db, code, nom)
        site.nom = nom or site.nom
        if i_composante is not None and _to_str(_val(row, i_composante)):
            site.composante = _to_str(_val(row, i_composante))
        if i_ouvrage is not None and _to_str(_val(row, i_ouvrage)):
            site.ouvrage = _to_str(_val(row, i_ouvrage))
        if i_enjeu is not None:
            site.enjeu_foncier = _to_str(_val(row, i_enjeu)) or site.enjeu_foncier
        d = _to_date(_val(row, i_besoin))
        if d:
            site.date_besoin_liberation = d
        if i_pr is not None:
            site.statut_pr = _to_str(_val(row, i_pr)) or site.statut_pr
        d = _to_date(_val(row, i_butoir))
        if d:
            site.date_butoir = d
        if i_dup is not None:
            site.dup_reference = _to_str(_val(row, i_dup)) or site.dup_reference
        if i_cess is not None:
            site.cessibilite_reference = _to_str(_val(row, i_cess)) or site.cessibilite_reference
        if i_cae is not None:
            site.cae_reference = _to_str(_val(row, i_cae)) or site.cae_reference
        if i_alerte is not None:
            site.alerte = _to_str(_val(row, i_alerte)) or site.alerte
        if i_resp is not None:
            site.responsable = _to_str(_val(row, i_resp)) or site.responsable
        if i_obs is not None:
            site.observations = _to_str(_val(row, i_obs)) or site.observations
        nb = _to_num(_val(row, i_nbparc))
        if nb:
            site.nb_parcelles = int(nb)
        surf = _to_num(_val(row, i_surf))
        if surf:
            site.surface_totale_m2 = surf
        site.source_file = filename
        n += 1
    return n


def _import_parcelles(db: Session, ws, header_row: int, filename: str, site_by_code: dict) -> int:
    h = _header_index(ws, header_row)
    i_code = _pick(h, ["id parcelle"])
    i_site = _pick(h, ["id site"])
    i_ep = _pick(h, ["ep n"])
    i_ref = _pick(h, ["reference fonciere"])
    i_loc = _pick(h, ["localisation"])
    i_nomprop = _pick(h, ["nom de la propriete"])
    i_statut = _pick(h, ["statut juridique"])
    i_nature = _pick(h, ["nature du bien"])
    i_circuit = _pick(h, ["circuit"])
    i_prop = _pick(h, ["proprietaire(s) inscrit", "proprietaire"])
    i_csj = _pick(h, ["date du csj"])
    i_charges = _pick(h, ["charges et inscriptions"])
    i_concord = _pick(h, ["concordance csj"])
    i_anom = _pick(h, ["anomalie documentaire"])
    i_recons = _pick(h, ["reconstitution"])
    i_surftot = _pick(h, ["superficie totale propriete", "superficie totale (m2)", "superficie totale cisj"])
    i_surfproj = _pick(h, ["superficie projet"])
    i_pct = _pick(h, ["% emprise"])
    i_typeemp = _pick(h, ["type d'emprise", "type emprise"])
    i_reliquat = _pick(h, ["reliquat viable"])
    i_ouvrage = _pick(h, ["ouvrage / consistance", "ouvrage"])
    i_mises = _pick(h, ["mises en valeur"])
    i_nbpap = _pick(h, ["nb pap"])
    i_etape = _pick(h, ["derniere etape acquise", "etape actuelle", "securisation fonciere complete"],
                    ["derniere etape acquise", "etape actuelle"])
    i_rang = _pick(h, ["rang acquis"])
    i_pctav = _pick(h, ["% avancement"])
    i_dateetape = _pick(h, ["date etape acquise", "date de l'etape"])
    i_action = _pick(h, ["prochaine etape", "prochaine action"])
    i_resp = _pick(h, ["responsable"])
    i_echeance = _pick(h, ["echeance"])
    i_libbase = _pick(h, ["liberation projetee"])
    i_libaccel = _pick(h, ["accelere"])
    i_libeff = _pick(h, ["date liberation effective"])
    i_alerte = _pick(h, ["alerte dup"])
    i_vigil = _pick(h, ["points de vigilance"])
    i_risque = _pick(h, ["niveau de risque"])
    i_obs = _pick(h, ["observations / blocages", "observations"])
    i_srcstat = _pick(h, ["statut source", "statut connu a la reprise"])

    n = 0
    for row in _iter_data(ws, header_row):
        code = _to_str(_val(row, i_code))
        ref = _to_str(_val(row, i_ref))
        if not code and not ref:
            continue
        code_site = _to_str(_val(row, i_site))
        site = site_by_code.get(code_site)
        if not site and code_site:
            site = _get_or_create_site(db, code_site, None)
            site_by_code[code_site] = site
        parcelle = _get_or_create_parcelle(db, code, site.id if site else None)
        parcelle.site_id = site.id if site else parcelle.site_id
        parcelle.numero_ep = _to_str(_val(row, i_ep)) or parcelle.numero_ep
        parcelle.reference_titre = ref or parcelle.reference_titre
        parcelle.section_localite = _to_str(_val(row, i_loc)) or parcelle.section_localite
        parcelle.localisation = _to_str(_val(row, i_loc)) or parcelle.localisation
        parcelle.nom_propriete = _to_str(_val(row, i_nomprop)) or parcelle.nom_propriete
        parcelle.statut_juridique = _to_str(_val(row, i_statut)) or parcelle.statut_juridique
        parcelle.nature_bien = _to_str(_val(row, i_nature)) or parcelle.nature_bien
        parcelle.circuit = _to_str(_val(row, i_circuit)) or parcelle.circuit
        parcelle.proprietaire = _to_str(_val(row, i_prop)) or parcelle.proprietaire
        parcelle.date_csj = _to_date(_val(row, i_csj)) or parcelle.date_csj
        parcelle.charges_inscriptions = _to_str(_val(row, i_charges)) or parcelle.charges_inscriptions
        parcelle.concordance_csj = _to_str(_val(row, i_concord)) or parcelle.concordance_csj
        parcelle.anomalie_documentaire = _to_str(_val(row, i_anom)) or parcelle.anomalie_documentaire
        parcelle.reconstitution = _to_str(_val(row, i_recons)) or parcelle.reconstitution
        v = _to_num(_val(row, i_surftot))
        if v:
            parcelle.surface_totale_m2 = v
        v = _to_num(_val(row, i_surfproj))
        if v:
            parcelle.superficie_projet_m2 = v
            parcelle.surface_emprise_m2 = v
        v = _to_num(_val(row, i_pct))
        if v is not None:
            parcelle.pct_emprise = v
        parcelle.type_emprise = _to_str(_val(row, i_typeemp)) or parcelle.type_emprise
        parcelle.reliquat_viable = _to_str(_val(row, i_reliquat)) or parcelle.reliquat_viable
        parcelle.ouvrage = _to_str(_val(row, i_ouvrage)) or parcelle.ouvrage
        parcelle.mises_en_valeur = _to_str(_val(row, i_mises)) or parcelle.mises_en_valeur
        v = _to_num(_val(row, i_nbpap))
        if v is not None:
            parcelle.nb_pap = int(v)
        parcelle.etape_actuelle = _to_str(_val(row, i_etape)) or parcelle.etape_actuelle
        v = _to_num(_val(row, i_rang))
        if v is not None:
            parcelle.rang_acquis = int(v)
        v = _to_num(_val(row, i_pctav))
        if v is not None:
            parcelle.pct_avancement = v
        parcelle.date_etape = _to_date(_val(row, i_dateetape)) or parcelle.date_etape
        parcelle.prochaine_action = _to_str(_val(row, i_action)) or parcelle.prochaine_action
        parcelle.responsable = _to_str(_val(row, i_resp)) or parcelle.responsable
        parcelle.echeance = _to_date(_val(row, i_echeance)) or parcelle.echeance
        parcelle.liberation_projetee_base = _to_date(_val(row, i_libbase)) or parcelle.liberation_projetee_base
        parcelle.liberation_projetee_accel = _to_date(_val(row, i_libaccel)) or parcelle.liberation_projetee_accel
        parcelle.date_liberation_effective = _to_date(_val(row, i_libeff)) or parcelle.date_liberation_effective
        parcelle.alerte_dup = _to_str(_val(row, i_alerte)) or parcelle.alerte_dup
        parcelle.points_vigilance = _to_str(_val(row, i_vigil)) or parcelle.points_vigilance
        parcelle.niveau_risque = _to_str(_val(row, i_risque)) or parcelle.niveau_risque
        parcelle.observations = _to_str(_val(row, i_obs)) or parcelle.observations
        parcelle.source_statut = _to_str(_val(row, i_srcstat)) or parcelle.source_statut
        parcelle.source_file = filename
        n += 1
    return n


def _import_paps(db: Session, ws, header_row: int, filename: str, parcelle_by_code: dict) -> int:
    h = _header_index(ws, header_row)
    i_code = _pick(h, ["id pap"])
    i_parc = _pick(h, ["id parcelle"])
    i_nom = _pick(h, ["nom et prenoms", "nom / raison sociale", "nom"])
    i_qualite = _pick(h, ["qualite"])
    i_csj = _pick(h, ["inscrit au csj", "inscrit au cisj"])
    i_pieces = _pick(h, ["pieces justificatives"])
    i_nes = _pick(h, ["categorie nes"])
    i_vuln = _pick(h, ["vulnerable"])
    i_motif = _pick(h, ["motif de vulnerabilite"])
    i_terrain = _pick(h, ["terrain perdu"])
    i_bati = _pick(h, ["bati"])
    i_cult = _pick(h, ["cultures"])
    i_revenus = _pick(h, ["perte de revenus"])
    i_cae = _pick(h, ["indemnite cae"])
    i_pr = _pick(h, ["complement valeur", "complement"])
    i_prms = _pick(h, ["assistance"])
    i_total = _pick(h, ["total"])
    i_accord = _pick(h, ["accord / pv", "accord"])
    i_dossier = _pick(h, ["dossier de paiement"])
    i_tresor = _pick(h, ["transmis au tresor"])
    i_paie = _pick(h, ["paiement effectif"])
    i_mode = _pick(h, ["mode de paiement"])
    i_nplainte = _pick(h, ["n plainte", "numero de plainte", "plainte mgp"])
    i_splainte = _pick(h, ["statut plainte", "statut recensement", "plainte / doleance"])
    i_lib = _pick(h, ["liberation"])
    i_obs = _pick(h, ["observations"])

    n = 0
    for row in _iter_data(ws, header_row):
        code = _to_str(_val(row, i_code))
        nom = _to_str(_val(row, i_nom))
        if not code and not nom:
            continue
        code_parc = _to_str(_val(row, i_parc))
        parcelle = parcelle_by_code.get(code_parc)
        if not parcelle and code_parc:
            parcelle = _get_or_create_parcelle(db, code_parc, None)
            parcelle_by_code[code_parc] = parcelle
        pap = _get_or_create_pap(db, code, parcelle.id if parcelle else None)
        pap.parcelle_id = parcelle.id if parcelle else pap.parcelle_id
        if nom:
            pap.nom = nom
        pap.qualite = _to_str(_val(row, i_qualite)) or pap.qualite
        pap.inscrit_csj = _to_str(_val(row, i_csj)) or pap.inscrit_csj
        pap.pieces_justificatives = _to_str(_val(row, i_pieces)) or pap.pieces_justificatives
        pap.categorie_nes5 = _to_str(_val(row, i_nes)) or pap.categorie_nes5
        pap.vulnerable = _to_str(_val(row, i_vuln)) or pap.vulnerable
        pap.motif_vulnerabilite = _to_str(_val(row, i_motif)) or pap.motif_vulnerabilite
        v = _to_num(_val(row, i_terrain))
        if v:
            pap.terrain_perdu_m2 = v
        pap.bati = _to_str(_val(row, i_bati)) or pap.bati
        pap.cultures_arbres = _to_str(_val(row, i_cult)) or pap.cultures_arbres
        pap.perte_revenus = _to_str(_val(row, i_revenus)) or pap.perte_revenus
        v = _to_num(_val(row, i_cae))
        if v is not None:
            pap.indemnite_cae = v
        v = _to_num(_val(row, i_pr))
        if v is not None:
            pap.complement_pr = v
        v = _to_num(_val(row, i_prms))
        if v is not None:
            pap.assistance_prms = v
        v = _to_num(_val(row, i_total))
        if v is not None:
            pap.total = v
        pap.accord_pv_date = _to_date(_val(row, i_accord)) or pap.accord_pv_date
        pap.dossier_paiement = _to_str(_val(row, i_dossier)) or pap.dossier_paiement
        pap.transmis_tresor = _to_date(_val(row, i_tresor)) or pap.transmis_tresor
        pap.paiement_effectif = _to_date(_val(row, i_paie)) or pap.paiement_effectif
        pap.mode_paiement = _to_str(_val(row, i_mode)) or pap.mode_paiement
        pap.numero_plainte = _to_str(_val(row, i_nplainte)) or pap.numero_plainte
        pap.statut_plainte = _to_str(_val(row, i_splainte)) or pap.statut_plainte
        pap.liberation_date = _to_date(_val(row, i_lib)) or pap.liberation_date
        pap.observations = _to_str(_val(row, i_obs)) or pap.observations
        pap.source_file = filename
        if pap.total is None:
            parts = [x for x in (pap.indemnite_cae, pap.complement_pr, pap.assistance_prms) if x is not None]
            if parts:
                pap.total = sum(float(x) for x in parts)
        n += 1
    return n


_MOIS_FR = {
    "janvier": 1, "fevrier": 2, "mars": 3, "avril": 4, "mai": 5, "juin": 6,
    "juillet": 7, "aout": 8, "septembre": 9, "octobre": 10, "novembre": 11, "decembre": 12,
}


def _french_date(text) -> date | None:
    """Extrait une date d'un libelle type '27 juillet 2026'."""
    if not text:
        return None
    import re

    t = _norm(text)
    m = re.search(r"(\d{1,2})\s+([a-z]+)\s+(\d{4})", t)
    if m and m.group(2) in _MOIS_FR:
        return date(int(m.group(3)), _MOIS_FR[m.group(2)], int(m.group(1)))
    return None


def _dao_reference_date(ws) -> date | None:
    for row in ws.iter_rows(min_row=1, max_row=min(8, ws.max_row), values_only=True):
        for cell in row:
            if cell and "date mise a jour" in _norm(cell):
                d = _french_date(cell)
                if d:
                    return d
    return date.today()


def _derive_dao_statut(signature, remise, prevision, ref_date) -> str:
    """Statut du DAO deduit des dates : Signé > Offre remise > AO lancé > À lancer."""
    if signature:
        return "signe"
    if remise:
        return "offres_remises"
    if prevision and ref_date and prevision <= ref_date:
        return "en_cours"
    return "a_lancer"


def _get_or_create_dao(db: Session, numero: str, intitule: str, montant) -> Dao:
    query = db.query(Dao).filter(Dao.numero == numero, Dao.intitule == intitule)
    query = query.filter(Dao.montant_usd.is_(None)) if montant is None else query.filter(Dao.montant_usd == montant)
    dao = query.first()
    if not dao:
        dao = Dao(numero=numero, intitule=intitule, montant_usd=montant)
        db.add(dao)
        db.flush()
    return dao


def _import_daos(db: Session, ws, header_row: int, filename: str) -> int:
    h = _header_index(ws, header_row)
    i_numero = _pick(h, ["#"])
    i_step = _pick(h, ["step"])
    i_intitule = _pick(h, ["intitule du projet", "intitule"])
    i_montant = _pick(h, ["montant (m usd)"], ["montant"])
    i_revue = _pick(h, ["type de revue"])
    i_prev_orig = _pick(h, ["lancement convenu"], ["lancement convenu"])
    i_prev_maj = _pick(h, ["prevision de lancement"], ["prevision de lancement"])
    i_remise = _pick(h, ["date de remise des offres", "remise des offres"])
    i_duree = _pick(h, ["duree des travaux", "duree"])
    i_sign = _pick(h, ["signature de contrat"], ["signature de contrat"])

    ref_date = _dao_reference_date(ws)
    programme = None
    n = 0
    for row in _iter_data(ws, header_row):
        # "#" = numero de DAO ; "STEP" = code marche (colonne distincte)
        numero = _to_str(_val(row, i_numero))
        step = _to_str(_val(row, i_step))
        intitule = _to_str(_val(row, i_intitule))
        if not numero and not step and not intitule:
            # ligne de section (TANA / VILLES SECONDAIRES / UGP-MEAH)
            section = _to_str(row[0]) if row else None
            if section:
                programme = section
            continue
        if not intitule and not step:
            continue
        numero = numero or step or intitule[:40]
        montant = _to_num(_val(row, i_montant))

        dao = _get_or_create_dao(db, numero, intitule, montant)
        dao.intitule = intitule
        if montant is not None:
            dao.montant_usd = montant
        dao.code_step = step

        revue = _norm(_val(row, i_revue))
        if "priori" in revue and "post" not in revue:
            dao.type_revue = "a_priori"
        elif "post" in revue:
            dao.type_revue = "a_posteriori"

        prev_orig = _to_date(_val(row, i_prev_orig))
        prev_maj = _to_date(_val(row, i_prev_maj))
        dao.date_lancement_prevue = prev_maj or prev_orig
        dao.date_remise_offres = _to_date(_val(row, i_remise))
        dao.date_signature_contrat = _to_date(_val(row, i_sign))

        dao.duree_travaux = _to_str(_val(row, i_duree))
        dao.duree_travaux_mois = parse_duree_mois(dao.duree_travaux)

        if programme:
            dao.zone = {"tana": "Grand Tanà", "villes secondaires": "Ville secondaire"}.get(
                _norm(programme), programme
            )
            dao.programme = "PAAEP"

        dao.statut_contrat = _derive_dao_statut(
            dao.date_signature_contrat, dao.date_remise_offres, dao.date_lancement_prevue, ref_date
        )
        n += 1
    return n


# ---------------------------------------------------------------------------
# Point d'entree
# ---------------------------------------------------------------------------
def import_workbook(db: Session, filename: str, content: bytes) -> dict:
    wb = load_workbook(__import__("io").BytesIO(content), data_only=True)
    result = {"fichier": filename, "sites": 0, "parcelles": 0, "paps": 0, "daos": 0, "onglets": []}

    site_sheets = [s for s in wb.sheetnames if _norm(s) in ("sites", "sites_mjg")]
    parc_sheets = [s for s in wb.sheetnames if _norm(s) in ("parcelles", "parcelles_mjg")]
    pap_sheets = [s for s in wb.sheetnames if _norm(s) in ("pap", "pap_mjg")]
    dao_sheets = [
        s for s in wb.sheetnames
        if s not in site_sheets + parc_sheets + pap_sheets
        and any(k in _norm(s) for k in ("dao", "strategique", "dashboard", "planning"))
    ]

    for title in dao_sheets:
        ws = wb[title]
        hr = _find_header_row(ws, DAO_KEYS)
        if hr is None:
            continue
        result["daos"] += _import_daos(db, ws, hr, filename)
        result["onglets"].append(title)
        db.flush()

    site_by_code: dict = {}
    for title in site_sheets:
        ws = wb[title]
        hr = _find_header_row(ws, SITE_KEYS)
        if hr is None:
            continue
        result["sites"] += _import_sites(db, ws, hr, filename)
        result["onglets"].append(title)
        db.flush()
        for s in db.query(Site).filter(Site.code.isnot(None)).all():
            site_by_code.setdefault(s.code, s)

    parcelle_by_code: dict = {}
    for title in parc_sheets:
        ws = wb[title]
        hr = _find_header_row(ws, PARCELLE_KEYS)
        if hr is None:
            continue
        result["parcelles"] += _import_parcelles(db, ws, hr, filename, site_by_code)
        result["onglets"].append(title)
        db.flush()
        for p in db.query(ParcellePap).filter(ParcellePap.code_parcelle.isnot(None)).all():
            parcelle_by_code.setdefault(p.code_parcelle, p)

    for title in pap_sheets:
        ws = wb[title]
        hr = _find_header_row(ws, PAP_KEYS)
        if hr is None:
            continue
        result["paps"] += _import_paps(db, ws, hr, filename, parcelle_by_code)
        result["onglets"].append(title)

    db.flush()
    _derive_referentiels(db)
    _refresh_counts(db)
    db.add(
        DocumentSource(
            fichier=filename,
            entite="import_foncier",
            description=f"Sites={result['sites']} Parcelles={result['parcelles']} PAP={result['paps']} DAO={result['daos']}",
        )
    )
    db.commit()
    return result


def _refresh_counts(db: Session) -> None:
    for site in db.query(Site).all():
        count = db.query(func.count(ParcellePap.id)).filter(ParcellePap.site_id == site.id).scalar()
        site.nb_parcelles = count or 0
    pap_counts = (
        db.query(ParcellePap.id, func.count(Pap.id))
        .join(Pap, Pap.parcelle_id == ParcellePap.id)
        .group_by(ParcellePap.id)
        .all()
    )
    for parcelle_id, count in pap_counts:
        p = db.get(ParcellePap, parcelle_id)
        if p:
            p.nb_pap = count


def _derive_referentiels(db: Session) -> None:
    """Complete nature du bien / circuit a partir du statut juridique."""
    refs = [(r.statut, r.nature_bien, r.circuit) for r in db.query(RefStatutJuridique).all()]
    for p in db.query(ParcellePap).all():
        if not p.statut_juridique or (p.nature_bien and p.circuit):
            continue
        match = next(((n, c) for s, n, c in refs if s == p.statut_juridique), None)
        if not match:
            base = p.statut_juridique.split("(")[0].strip().lower()
            match = next(((n, c) for s, n, c in refs if s.split("(")[0].strip().lower() == base), None)
        if match:
            p.nature_bien = p.nature_bien or match[0]
            p.circuit = p.circuit or match[1]
