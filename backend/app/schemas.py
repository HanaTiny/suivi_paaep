from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------------------
# Referentiel
# ---------------------------------------------------------------------------
class RegionOut(ORMModel):
    id: int
    code: Optional[str] = None
    nom: str
    chef_lieu: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    superficie_km2: Optional[int] = None


class DistrictOut(ORMModel):
    id: int
    code: Optional[str] = None
    nom: str
    region_id: Optional[int] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None


class CommuneOut(ORMModel):
    id: int
    code: Optional[str] = None
    nom: str
    district_id: Optional[int] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    lat_wgs84: Optional[float] = None
    lon_wgs84: Optional[float] = None


class ProcedureEtapeOut(ORMModel):
    id: int
    ordre: int
    code: str
    libelle: str


class ProcedureTypeOut(ORMModel):
    id: int
    code: str
    libelle: str
    description: Optional[str] = None
    etapes: list[ProcedureEtapeOut] = []


class ParametreOut(ORMModel):
    cle: str
    valeur: Optional[str] = None
    description: Optional[str] = None


# ---------------------------------------------------------------------------
# DAO
# ---------------------------------------------------------------------------
class DaoBase(BaseModel):
    numero: str
    intitule: str
    montant_usd: Optional[Decimal] = None
    type_revue: Optional[str] = None
    programme: Optional[str] = None
    zone: Optional[str] = None
    code_step: Optional[str] = None
    date_lancement_prevue: Optional[date] = None
    date_lancement_reelle: Optional[date] = None
    date_remise_offres: Optional[date] = None
    date_signature_contrat: Optional[date] = None
    duree_travaux: Optional[str] = None
    duree_travaux_mois: Optional[int] = None
    statut_contrat: Optional[str] = None


class DaoCreate(DaoBase):
    pass


class DaoUpdate(BaseModel):
    numero: Optional[str] = None
    intitule: Optional[str] = None
    montant_usd: Optional[Decimal] = None
    type_revue: Optional[str] = None
    programme: Optional[str] = None
    zone: Optional[str] = None
    code_step: Optional[str] = None
    date_lancement_prevue: Optional[date] = None
    date_lancement_reelle: Optional[date] = None
    date_remise_offres: Optional[date] = None
    date_signature_contrat: Optional[date] = None
    duree_travaux: Optional[str] = None
    duree_travaux_mois: Optional[int] = None
    statut_contrat: Optional[str] = None


class DaoOut(ORMModel):
    id: int
    numero: str
    intitule: str
    montant_usd: Optional[Decimal] = None
    type_revue: Optional[str] = None
    programme: Optional[str] = None
    zone: Optional[str] = None
    code_step: Optional[str] = None
    date_lancement_prevue: Optional[date] = None
    date_lancement_reelle: Optional[date] = None
    date_remise_offres: Optional[date] = None
    date_signature_contrat: Optional[date] = None
    duree_travaux: Optional[str] = None
    duree_travaux_mois: Optional[int] = None
    statut_contrat: Optional[str] = None
    nb_sites: int = 0


class DaoSiteLink(BaseModel):
    site_id: int
    lot: Optional[str] = None
    lot_id: Optional[int] = None


class DaoRattachementUpdate(BaseModel):
    lot_id: Optional[int] = None


class DaoLotBase(BaseModel):
    numero: str
    libelle: Optional[str] = None
    ordre: Optional[int] = 0


class DaoLotCreate(DaoLotBase):
    pass


class DaoLotUpdate(BaseModel):
    numero: Optional[str] = None
    libelle: Optional[str] = None
    ordre: Optional[int] = None


class DaoLotOut(DaoLotBase, ORMModel):
    id: int
    dao_id: Optional[int] = None


# ---------------------------------------------------------------------------
# Etapes / Actions / Sous-actions d'un DAO (arborescence auto-referencee)
# ---------------------------------------------------------------------------
class DaoEtapeBase(BaseModel):
    parent_id: Optional[int] = None
    code: Optional[str] = None
    libelle: str
    description: Optional[str] = None
    volet: Optional[str] = None
    resultat_attendu: Optional[str] = None
    responsable: Optional[str] = None
    priorite: Optional[str] = "Normale"
    statut: Optional[str] = "a_initier"
    situation: Optional[str] = None
    observations: Optional[str] = None
    date_echeance: Optional[date] = None
    date_realisation: Optional[date] = None
    reference_source: Optional[str] = None
    ordre: Optional[int] = 0


class DaoEtapeCreate(DaoEtapeBase):
    pass


class DaoEtapeUpdate(BaseModel):
    parent_id: Optional[int] = None
    code: Optional[str] = None
    libelle: Optional[str] = None
    description: Optional[str] = None
    volet: Optional[str] = None
    resultat_attendu: Optional[str] = None
    responsable: Optional[str] = None
    priorite: Optional[str] = None
    statut: Optional[str] = None
    situation: Optional[str] = None
    observations: Optional[str] = None
    date_echeance: Optional[date] = None
    date_realisation: Optional[date] = None
    reference_source: Optional[str] = None
    ordre: Optional[int] = None


class DaoEtapeOut(DaoEtapeBase, ORMModel):
    id: int
    dao_id: Optional[int] = None
    sous_actions: list["DaoEtapeOut"] = []
    nb_sous_actions: int = 0
    nb_terminees: int = 0
    pct_avancement: Optional[float] = None


DaoEtapeOut.model_rebuild()


class ParcelleEtapeBase(BaseModel):
    parent_id: Optional[int] = None
    circuit: Optional[str] = None
    rang: Optional[int] = None
    code: Optional[str] = None
    libelle: str
    statut: Optional[str] = "a_initier"
    responsable: Optional[str] = None
    reference_source: Optional[str] = None
    date_prevue: Optional[date] = None
    date_realisation: Optional[date] = None
    commentaire: Optional[str] = None
    champ1: Optional[str] = None
    champ2: Optional[str] = None
    ordre: Optional[int] = 0


class ParcelleEtapeCreate(ParcelleEtapeBase):
    pass


class ParcelleEtapeUpdate(BaseModel):
    parent_id: Optional[int] = None
    circuit: Optional[str] = None
    rang: Optional[int] = None
    code: Optional[str] = None
    libelle: Optional[str] = None
    statut: Optional[str] = None
    responsable: Optional[str] = None
    reference_source: Optional[str] = None
    date_prevue: Optional[date] = None
    date_realisation: Optional[date] = None
    commentaire: Optional[str] = None
    champ1: Optional[str] = None
    champ2: Optional[str] = None
    ordre: Optional[int] = None


class ParcelleEtapeOut(ParcelleEtapeBase, ORMModel):
    id: int
    parcelle_id: Optional[int] = None
    sous_actions: list["ParcelleEtapeOut"] = []
    nb_sous_actions: int = 0
    nb_terminees: int = 0
    champ1_label: Optional[str] = None
    champ1_type: Optional[str] = None
    champ2_label: Optional[str] = None
    champ2_type: Optional[str] = None


ParcelleEtapeOut.model_rebuild()


# ---------------------------------------------------------------------------
# Site
# ---------------------------------------------------------------------------
class SiteBase(BaseModel):
    code: Optional[str] = None
    nom: str
    zone: Optional[str] = None
    composante: Optional[str] = None
    ville_district: Optional[str] = None
    ouvrage: Optional[str] = None
    region_id: Optional[int] = None
    district_id: Optional[int] = None
    commune_id: Optional[int] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    statut_foncier: Optional[str] = None
    procedure_type_id: Optional[int] = None
    enjeu_foncier: Optional[str] = None
    date_besoin_liberation: Optional[date] = None
    justification_date_besoin: Optional[str] = None
    statut_pr: Optional[str] = None
    date_butoir: Optional[date] = None
    dup_reference: Optional[str] = None
    cessibilite_reference: Optional[str] = None
    cae_reference: Optional[str] = None
    alerte: Optional[str] = None
    responsable: Optional[str] = None
    nb_parcelles: Optional[int] = 0
    surface_totale_m2: Optional[Decimal] = None
    observations: Optional[str] = None
    observations_blocages: Optional[str] = None


class SiteCreate(SiteBase):
    pass


class SiteUpdate(BaseModel):
    code: Optional[str] = None
    nom: Optional[str] = None
    zone: Optional[str] = None
    composante: Optional[str] = None
    ville_district: Optional[str] = None
    ouvrage: Optional[str] = None
    region_id: Optional[int] = None
    district_id: Optional[int] = None
    commune_id: Optional[int] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    statut_foncier: Optional[str] = None
    procedure_type_id: Optional[int] = None
    enjeu_foncier: Optional[str] = None
    date_besoin_liberation: Optional[date] = None
    justification_date_besoin: Optional[str] = None
    statut_pr: Optional[str] = None
    date_butoir: Optional[date] = None
    dup_reference: Optional[str] = None
    cessibilite_reference: Optional[str] = None
    cae_reference: Optional[str] = None
    alerte: Optional[str] = None
    responsable: Optional[str] = None
    nb_parcelles: Optional[int] = None
    surface_totale_m2: Optional[Decimal] = None
    observations: Optional[str] = None
    observations_blocages: Optional[str] = None


class EtapeOut(ORMModel):
    id: int
    site_id: Optional[int] = None
    ordre: int
    libelle: str
    statut: str
    date_prevue: Optional[date] = None
    date_realisation: Optional[date] = None
    commentaire: Optional[str] = None


class SiteOut(ORMModel):
    id: int
    code: Optional[str] = None
    nom: str
    zone: Optional[str] = None
    composante: Optional[str] = None
    ville_district: Optional[str] = None
    ouvrage: Optional[str] = None
    region_id: Optional[int] = None
    district_id: Optional[int] = None
    commune_id: Optional[int] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    statut_foncier: Optional[str] = None
    procedure_type_id: Optional[int] = None
    enjeu_foncier: Optional[str] = None
    date_besoin_liberation: Optional[date] = None
    justification_date_besoin: Optional[str] = None
    statut_pr: Optional[str] = None
    date_butoir: Optional[date] = None
    dup_reference: Optional[str] = None
    cessibilite_reference: Optional[str] = None
    cae_reference: Optional[str] = None
    alerte: Optional[str] = None
    responsable: Optional[str] = None
    nb_parcelles: Optional[int] = None
    surface_totale_m2: Optional[Decimal] = None
    observations: Optional[str] = None
    observations_blocages: Optional[str] = None
    avancement_pct: float = 0
    nb_alertes: int = 0
    nb_pap: int = 0
    nb_parcelles_reelles: int = 0


class SiteDetail(SiteOut):
    region_nom: Optional[str] = None
    district_nom: Optional[str] = None
    commune_nom: Optional[str] = None
    procedure: Optional[str] = None
    etapes: list[EtapeOut] = []
    daos: list[DaoOut] = []


# ---------------------------------------------------------------------------
# Parcelle / recensement / plainte / document
# ---------------------------------------------------------------------------
class ParcelleBase(BaseModel):
    code_parcelle: Optional[str] = None
    site_id: Optional[int] = None
    dao_id: Optional[int] = None
    numero_ep: Optional[str] = None
    reference_titre: Optional[str] = None
    section_localite: Optional[str] = None
    localisation: Optional[str] = None
    region: Optional[str] = None
    district: Optional[str] = None
    commune: Optional[str] = None
    fokontany: Optional[str] = None
    nom_propriete: Optional[str] = None
    proprietaire: Optional[str] = None
    ayant_droit: Optional[str] = None
    statut_juridique: Optional[str] = None
    nature_bien: Optional[str] = None
    circuit: Optional[str] = None
    date_csj: Optional[date] = None
    charges_inscriptions: Optional[str] = None
    concordance_csj: Optional[str] = None
    anomalie_documentaire: Optional[str] = None
    reconstitution: Optional[str] = None
    surface_totale_m2: Optional[Decimal] = None
    surface_emprise_m2: Optional[Decimal] = None
    superficie_projet_m2: Optional[Decimal] = None
    pct_emprise: Optional[Decimal] = None
    type_emprise: Optional[str] = None
    reliquat_viable: Optional[str] = None
    ouvrage: Optional[str] = None
    mises_en_valeur: Optional[str] = None
    nb_pap: Optional[int] = None
    etape_actuelle: Optional[str] = None
    rang_acquis: Optional[int] = None
    pct_avancement: Optional[Decimal] = None
    date_etape: Optional[date] = None
    prochaine_action: Optional[str] = None
    responsable: Optional[str] = None
    echeance: Optional[date] = None
    liberation_projetee_base: Optional[date] = None
    liberation_projetee_accel: Optional[date] = None
    date_liberation_effective: Optional[date] = None
    alerte_dup: Optional[str] = None
    points_vigilance: Optional[str] = None
    niveau_risque: Optional[str] = None
    statut: Optional[str] = None
    montant_indemnisation: Optional[Decimal] = None
    statut_paiement: Optional[str] = None
    observations: Optional[str] = None
    source_file: Optional[str] = None
    source_statut: Optional[str] = None
    qualite_donnee: Optional[str] = "saisie"


class ParcelleCreate(ParcelleBase):
    pass


class ParcelleOut(ParcelleBase, ORMModel):
    id: int
    site_nom: Optional[str] = None
    dao_numero: Optional[str] = None
    dao_intitule: Optional[str] = None
    nb_pap_reelles: int = 0


class PapBase(BaseModel):
    code_pap: Optional[str] = None
    parcelle_id: Optional[int] = None
    nom: str
    qualite: Optional[str] = None
    inscrit_csj: Optional[str] = None
    pieces_justificatives: Optional[str] = None
    categorie_nes5: Optional[str] = None
    vulnerable: Optional[str] = None
    motif_vulnerabilite: Optional[str] = None
    terrain_perdu_m2: Optional[Decimal] = None
    bati: Optional[str] = None
    cultures_arbres: Optional[str] = None
    perte_revenus: Optional[str] = None
    indemnite_cae: Optional[Decimal] = None
    complement_pr: Optional[Decimal] = None
    assistance_prms: Optional[Decimal] = None
    total: Optional[Decimal] = None
    accord_pv_date: Optional[date] = None
    dossier_paiement: Optional[str] = None
    transmis_tresor: Optional[date] = None
    paiement_effectif: Optional[date] = None
    mode_paiement: Optional[str] = None
    numero_plainte: Optional[str] = None
    statut_plainte: Optional[str] = None
    liberation_date: Optional[date] = None
    observations: Optional[str] = None
    source_file: Optional[str] = None


class PapCreate(PapBase):
    pass


class PapOut(PapBase, ORMModel):
    id: int
    parcelle_code: Optional[str] = None
    site_id: Optional[int] = None
    site_nom: Optional[str] = None


class RefStatutJuridiqueOut(ORMModel):
    id: int
    statut: str
    nature_bien: str
    circuit: str
    ordre: int = 0


class CircuitEtapeOut(ORMModel):
    id: int
    circuit: str
    rang: int
    code: str
    libelle: str
    pct_avancement: Optional[Decimal] = None
    duree_jours_base: Optional[int] = None
    duree_jours_accel: Optional[int] = None
    bloquant_base: Optional[bool] = None
    bloquant_accel: Optional[bool] = None
    responsable: Optional[str] = None
    reference: Optional[str] = None
    source: str = "ref_procedures"


class VigilanceOut(ORMModel):
    id: int
    ordre: Optional[int] = None
    criticite: Optional[str] = None
    constat: Optional[str] = None
    risque: Optional[str] = None
    action: Optional[str] = None
    piece: Optional[str] = None
    acteur: Optional[str] = None
    source_file: Optional[str] = None


class EtapeUpdate(BaseModel):
    statut: Optional[str] = None
    date_prevue: Optional[date] = None
    date_realisation: Optional[date] = None
    commentaire: Optional[str] = None


class RecensementBase(BaseModel):
    site_id: Optional[int] = None
    statut_recensement: Optional[str] = None
    statut_bornage: Optional[str] = None
    date_derniere_mission: Optional[date] = None
    commentaire: Optional[str] = None


class RecensementCreate(RecensementBase):
    pass


class RecensementOut(RecensementBase, ORMModel):
    id: int


class PlainteBase(BaseModel):
    site_id: Optional[int] = None
    objet: str
    plaignant: Optional[str] = None
    date_depot: Optional[date] = None
    statut_traitement: Optional[str] = None
    date_resolution: Optional[date] = None
    commentaire: Optional[str] = None


class PlainteCreate(PlainteBase):
    pass


class PlainteOut(PlainteBase, ORMModel):
    id: int


class DocumentBase(BaseModel):
    fichier: str
    onglet: Optional[str] = None
    date_document: Optional[date] = None
    entite: Optional[str] = None
    entite_id: Optional[int] = None
    description: Optional[str] = None


class DocumentCreate(DocumentBase):
    pass


class DocumentOut(DocumentBase, ORMModel):
    id: int


# ---------------------------------------------------------------------------
# Auth / utilisateurs
# ---------------------------------------------------------------------------
class LoginRequest(BaseModel):
    username: str
    password: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: "UserOut"


class UserBase(BaseModel):
    username: str
    nom_complet: Optional[str] = None
    email: Optional[str] = None
    role: str = "LECTEUR"
    organisation: Optional[str] = None


class UserCreate(UserBase):
    password: str


class UserOut(UserBase, ORMModel):
    id: int
    is_active: bool = True
    last_login: Optional[datetime] = None


class UserUpdate(BaseModel):
    nom_complet: Optional[str] = None
    email: Optional[str] = None
    role: Optional[str] = None
    organisation: Optional[str] = None
    is_active: Optional[bool] = None
    password: Optional[str] = None


Token.model_rebuild()


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------
class DashboardResume(BaseModel):
    nb_daos: int
    nb_sites: int
    nb_parcelles: int
    nb_paps: int = 0
    nb_pap_payees: int = 0
    surface_projet_m2: float = 0
    montant_total_usd: float
    montant_indemnisations_ar: float = 0
    nb_alertes: int
    nb_plaintes_ouvertes: int
    par_statut_foncier: dict[str, int] = Field(default_factory=dict)
    par_statut_juridique: dict[str, int] = Field(default_factory=dict)
    par_circuit: dict[str, int] = Field(default_factory=dict)
    par_zone: dict[str, int] = Field(default_factory=dict)
    par_region: dict[str, int] = Field(default_factory=dict)
