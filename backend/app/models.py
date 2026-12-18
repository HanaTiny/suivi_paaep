from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import relationship

from .database import Base


# ---------------------------------------------------------------------------
# Referentiel geographique
# ---------------------------------------------------------------------------
class Region(Base):
    __tablename__ = "region"

    id = Column(Integer, primary_key=True)
    code = Column(String(20))
    nom = Column(String(255), nullable=False)
    chef_lieu = Column(String(150))
    latitude = Column(Float)
    longitude = Column(Float)
    superficie_km2 = Column(Integer)

    districts = relationship("District", back_populates="region")


class District(Base):
    __tablename__ = "district"

    id = Column(Integer, primary_key=True)
    code = Column(String(20))
    nom = Column(String(255), nullable=False)
    region_id = Column(Integer, ForeignKey("region.id"))
    latitude = Column(Float)
    longitude = Column(Float)
    superficie_km2 = Column(Integer)

    region = relationship("Region", back_populates="districts")
    communes = relationship("Commune", back_populates="district")


class Commune(Base):
    __tablename__ = "commune"

    id = Column(Integer, primary_key=True)
    code = Column(String(20))
    nom = Column(String(255), nullable=False)
    district_id = Column(Integer, ForeignKey("district.id"))
    latitude = Column(Float)
    longitude = Column(Float)
    lat_wgs84 = Column(Float)
    lon_wgs84 = Column(Float)
    superficie_km2 = Column(Integer)

    district = relationship("District", back_populates="communes")


# ---------------------------------------------------------------------------
# Referentiel procedures
# ---------------------------------------------------------------------------
class ProcedureType(Base):
    __tablename__ = "procedure_type"

    id = Column(Integer, primary_key=True)
    code = Column(String(50), nullable=False, unique=True)
    libelle = Column(String(255), nullable=False)
    description = Column(Text)

    etapes = relationship(
        "ProcedureEtapeModele",
        back_populates="procedure_type",
        order_by="ProcedureEtapeModele.ordre",
        cascade="all, delete-orphan",
    )


class ProcedureEtapeModele(Base):
    __tablename__ = "procedure_etape_modele"

    id = Column(Integer, primary_key=True)
    procedure_type_id = Column(Integer, ForeignKey("procedure_type.id", ondelete="CASCADE"), nullable=False)
    ordre = Column(Integer, nullable=False)
    code = Column(String(80), nullable=False)
    libelle = Column(String(255), nullable=False)

    procedure_type = relationship("ProcedureType", back_populates="etapes")


# ---------------------------------------------------------------------------
# DAO
# ---------------------------------------------------------------------------
class Dao(Base):
    __tablename__ = "dao"

    id = Column(Integer, primary_key=True)
    numero = Column(String(50), nullable=False)
    intitule = Column(Text, nullable=False)
    montant_usd = Column(Numeric(14, 2))
    type_revue = Column(String(30))
    programme = Column(String(80))
    zone = Column(String(50))
    code_step = Column(String(80))
    date_lancement_prevue = Column(Date)
    date_lancement_reelle = Column(Date)
    date_remise_offres = Column(Date)
    date_signature_contrat = Column(Date)
    duree_travaux = Column(String(80))
    duree_travaux_mois = Column(Integer)
    statut_contrat = Column(String(50), default="a_lancer")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    sites = relationship("DaoSite", back_populates="dao", cascade="all, delete-orphan")
    etapes = relationship(
        "DaoEtape",
        back_populates="dao",
        cascade="all, delete-orphan",
        primaryjoin="DaoEtape.dao_id == Dao.id",
    )
    lots = relationship(
        "DaoLot",
        back_populates="dao",
        cascade="all, delete-orphan",
        order_by="DaoLot.ordre",
    )


class DaoEtape(Base):
    __tablename__ = "dao_etape"

    id = Column(Integer, primary_key=True)
    dao_id = Column(Integer, ForeignKey("dao.id", ondelete="CASCADE"), nullable=False)
    parent_id = Column(Integer, ForeignKey("dao_etape.id", ondelete="CASCADE"))
    code = Column(String(50))
    libelle = Column(String(255), nullable=False)
    description = Column(Text)
    volet = Column(String(80))
    resultat_attendu = Column(String(255))
    responsable = Column(String(150))
    priorite = Column(String(20), default="Normale")
    statut = Column(String(20), default="a_initier")
    situation = Column(Text)
    observations = Column(Text)
    date_echeance = Column(Date)
    date_realisation = Column(Date)
    reference_source = Column(String(255))
    ordre = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    dao = relationship("Dao", back_populates="etapes")
    sous_actions = relationship(
        "DaoEtape",
        back_populates="parent",
        cascade="all, delete-orphan",
        order_by="DaoEtape.ordre",
    )
    parent = relationship("DaoEtape", back_populates="sous_actions", remote_side="DaoEtape.id")


class DaoSite(Base):
    __tablename__ = "dao_site"
    __table_args__ = (UniqueConstraint("dao_id", "site_id", "lot", name="dao_site_dao_id_site_id_lot_key"),)

    id = Column(Integer, primary_key=True)
    dao_id = Column(Integer, ForeignKey("dao.id", ondelete="CASCADE"), nullable=False)
    site_id = Column(Integer, ForeignKey("site.id", ondelete="CASCADE"), nullable=False)
    lot = Column(String(80))
    dao_lot_id = Column(Integer, ForeignKey("dao_lot.id", ondelete="SET NULL"))

    dao = relationship("Dao", back_populates="sites")
    site = relationship("Site", back_populates="daos")
    dao_lot = relationship("DaoLot")


class DaoLot(Base):
    __tablename__ = "dao_lot"

    id = Column(Integer, primary_key=True)
    dao_id = Column(Integer, ForeignKey("dao.id", ondelete="CASCADE"), nullable=False)
    numero = Column(String(80), nullable=False)
    libelle = Column(String(255))
    ordre = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    dao = relationship("Dao", back_populates="lots")


# ---------------------------------------------------------------------------
# Site
# ---------------------------------------------------------------------------
class Site(Base):
    __tablename__ = "site"

    id = Column(Integer, primary_key=True)
    code = Column(String(50))
    nom = Column(String(255), nullable=False)
    zone = Column(String(50))
    composante = Column(String(80))
    ville_district = Column(String(255))
    ouvrage = Column(String(255))
    region_id = Column(Integer, ForeignKey("region.id"))
    district_id = Column(Integer, ForeignKey("district.id"))
    commune_id = Column(Integer, ForeignKey("commune.id"))
    latitude = Column(Float)
    longitude = Column(Float)
    statut_foncier = Column(String(80))
    procedure_type_id = Column(Integer, ForeignKey("procedure_type.id"))
    enjeu_foncier = Column(String(30))
    date_besoin_liberation = Column(Date)
    justification_date_besoin = Column(String(255))
    statut_pr = Column(String(120))
    date_butoir = Column(Date)
    dup_reference = Column(String(255))
    cessibilite_reference = Column(String(255))
    cae_reference = Column(String(255))
    alerte = Column(String(60))
    responsable = Column(String(120))
    nb_parcelles = Column(Integer, default=0)
    surface_totale_m2 = Column(Numeric(18, 2))
    observations = Column(Text)
    observations_blocages = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    region = relationship("Region")
    district = relationship("District")
    commune = relationship("Commune")
    procedure_type = relationship("ProcedureType")
    daos = relationship("DaoSite", back_populates="site", cascade="all, delete-orphan")
    parcelles = relationship("ParcellePap", back_populates="site", cascade="all, delete-orphan")
    etapes = relationship(
        "SiteEtape", back_populates="site", cascade="all, delete-orphan", order_by="SiteEtape.ordre"
    )
    recensements = relationship("RecensementCel", back_populates="site", cascade="all, delete-orphan")
    plaintes = relationship("PlainteMgp", back_populates="site")


class ParcellePap(Base):
    __tablename__ = "parcelle_pap"

    id = Column(Integer, primary_key=True)
    code_parcelle = Column(String(50))
    site_id = Column(Integer, ForeignKey("site.id", ondelete="CASCADE"))
    dao_id = Column(Integer, ForeignKey("dao.id", ondelete="SET NULL"))
    numero_ep = Column(String(50))
    reference_titre = Column(String(255))
    section_localite = Column(String(255))
    localisation = Column(String(255))
    region = Column(String(150))
    district = Column(String(150))
    commune = Column(String(150))
    fokontany = Column(String(150))
    nom_propriete = Column(String(255))
    proprietaire = Column(String(255))
    ayant_droit = Column(String(255))
    # Situation juridique
    statut_juridique = Column(String(120))
    nature_bien = Column(String(80))
    circuit = Column(String(20))
    date_csj = Column(Date)
    charges_inscriptions = Column(Text)
    concordance_csj = Column(String(120))
    anomalie_documentaire = Column(String(120))
    reconstitution = Column(String(120))
    # Superficies et biens
    surface_totale_m2 = Column(Numeric(18, 2))
    surface_emprise_m2 = Column(Numeric(18, 2))
    superficie_projet_m2 = Column(Numeric(18, 2))
    pct_emprise = Column(Numeric(8, 4))
    type_emprise = Column(String(40))
    reliquat_viable = Column(String(120))
    ouvrage = Column(String(255))
    mises_en_valeur = Column(Text)
    # Procedure / pilotage
    nb_pap = Column(Integer, default=0)
    etape_actuelle = Column(String(255))
    rang_acquis = Column(Integer)
    pct_avancement = Column(Numeric(6, 2))
    date_etape = Column(Date)
    prochaine_action = Column(Text)
    responsable = Column(String(120))
    echeance = Column(Date)
    liberation_projetee_base = Column(Date)
    liberation_projetee_accel = Column(Date)
    date_liberation_effective = Column(Date)
    alerte_dup = Column(String(120))
    points_vigilance = Column(Text)
    niveau_risque = Column(String(30))
    # Compatibilite / historique
    statut = Column(String(80))
    montant_indemnisation = Column(Numeric(18, 2))
    statut_paiement = Column(String(50))
    observations = Column(Text)
    source_file = Column(String(255))
    source_statut = Column(String(255))
    qualite_donnee = Column(String(30), default="saisie")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    site = relationship("Site", back_populates="parcelles")
    dao = relationship("Dao")
    paps = relationship("Pap", back_populates="parcelle", cascade="all, delete-orphan")
    etapes = relationship(
        "ParcelleEtape",
        back_populates="parcelle",
        cascade="all, delete-orphan",
        order_by="ParcelleEtape.ordre",
    )


class ParcelleEtape(Base):
    __tablename__ = "parcelle_etape"

    id = Column(Integer, primary_key=True)
    parcelle_id = Column(Integer, ForeignKey("parcelle_pap.id", ondelete="CASCADE"), nullable=False)
    parent_id = Column(Integer, ForeignKey("parcelle_etape.id", ondelete="CASCADE"))
    circuit = Column(String(20))
    rang = Column(Integer)
    code = Column(String(50))
    libelle = Column(String(255), nullable=False)
    statut = Column(String(30), nullable=False, default="a_initier")
    responsable = Column(String(150))
    reference_source = Column(String(255))
    date_prevue = Column(Date)
    date_realisation = Column(Date)
    commentaire = Column(Text)
    champ1 = Column(String(255))
    champ2 = Column(Text)
    ordre = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    parcelle = relationship("ParcellePap", back_populates="etapes")
    sous_actions = relationship(
        "ParcelleEtape",
        back_populates="parent",
        cascade="all, delete-orphan",
        order_by="ParcelleEtape.ordre",
    )
    parent = relationship("ParcelleEtape", back_populates="sous_actions", remote_side="ParcelleEtape.id")


class Pap(Base):
    __tablename__ = "pap"

    id = Column(Integer, primary_key=True)
    code_pap = Column(String(50))
    parcelle_id = Column(Integer, ForeignKey("parcelle_pap.id", ondelete="CASCADE"))
    nom = Column(String(255), nullable=False)
    qualite = Column(String(120))
    inscrit_csj = Column(String(30))
    pieces_justificatives = Column(Text)
    categorie_nes5 = Column(String(120))
    vulnerable = Column(String(60))
    motif_vulnerabilite = Column(String(255))
    terrain_perdu_m2 = Column(Numeric(18, 2))
    bati = Column(Text)
    cultures_arbres = Column(Text)
    perte_revenus = Column(Text)
    indemnite_cae = Column(Numeric(18, 2))
    complement_pr = Column(Numeric(18, 2))
    assistance_prms = Column(Numeric(18, 2))
    total = Column(Numeric(18, 2))
    accord_pv_date = Column(Date)
    dossier_paiement = Column(String(60))
    transmis_tresor = Column(Date)
    paiement_effectif = Column(Date)
    mode_paiement = Column(String(80))
    numero_plainte = Column(String(80))
    statut_plainte = Column(String(80))
    liberation_date = Column(Date)
    observations = Column(Text)
    source_file = Column(String(255))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    parcelle = relationship("ParcellePap", back_populates="paps")


# ---------------------------------------------------------------------------
# Referentiels foncier : statut -> nature -> circuit, etapes, vigilance
# ---------------------------------------------------------------------------
class RefStatutJuridique(Base):
    __tablename__ = "ref_statut_juridique"

    id = Column(Integer, primary_key=True)
    statut = Column(String(120), nullable=False, unique=True)
    nature_bien = Column(String(80), nullable=False)
    circuit = Column(String(20), nullable=False)
    ordre = Column(Integer, default=0)


class CircuitEtape(Base):
    __tablename__ = "circuit_etape"

    id = Column(Integer, primary_key=True)
    circuit = Column(String(20), nullable=False)
    rang = Column(Integer, nullable=False)
    code = Column(String(120), nullable=False)
    libelle = Column(String(255), nullable=False)
    pct_avancement = Column(Numeric(6, 4))
    duree_jours_base = Column(Integer)
    duree_jours_accel = Column(Integer)
    bloquant_base = Column(Boolean, default=True)
    bloquant_accel = Column(Boolean, default=True)
    responsable = Column(String(120))
    reference = Column(String(255))
    source = Column(String(30), nullable=False, default="ref_procedures")


class CircuitTransition(Base):
    __tablename__ = "circuit_transition"

    id = Column(Integer, primary_key=True)
    circuit_from = Column(String(20), nullable=False, unique=True)
    after_code = Column(String(120), nullable=False)
    circuit_to = Column(String(20), nullable=False)
    libelle = Column(String(255))


class CircuitSousEtape(Base):
    __tablename__ = "circuit_sous_etape"

    id = Column(Integer, primary_key=True)
    circuit = Column(String(20), nullable=False)
    parent_code = Column(String(120), nullable=False)
    rang = Column(Integer, nullable=False)
    code = Column(String(120), nullable=False)
    libelle = Column(String(255), nullable=False)
    champ1_label = Column(String(80))
    champ1_type = Column(String(10))
    champ2_label = Column(String(80))
    champ2_type = Column(String(10))


class Vigilance(Base):
    __tablename__ = "vigilance"

    id = Column(Integer, primary_key=True)
    ordre = Column(Integer)
    criticite = Column(String(30))
    constat = Column(Text)
    risque = Column(Text)
    action = Column(Text)
    piece = Column(String(255))
    acteur = Column(String(180))
    source_file = Column(String(255))


class SiteEtape(Base):
    __tablename__ = "site_etape"

    id = Column(Integer, primary_key=True)
    site_id = Column(Integer, ForeignKey("site.id", ondelete="CASCADE"))
    procedure_etape_modele_id = Column(
        Integer, ForeignKey("procedure_etape_modele.id", ondelete="SET NULL")
    )
    ordre = Column(Integer, nullable=False)
    libelle = Column(String(255), nullable=False)
    statut = Column(String(30), nullable=False, default="a_initier")
    date_prevue = Column(Date)
    date_realisation = Column(Date)
    commentaire = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    site = relationship("Site", back_populates="etapes")


class RecensementCel(Base):
    __tablename__ = "recensement_cel"

    id = Column(Integer, primary_key=True)
    site_id = Column(Integer, ForeignKey("site.id", ondelete="CASCADE"))
    statut_recensement = Column(String(30))
    statut_bornage = Column(String(30))
    date_derniere_mission = Column(Date)
    commentaire = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    site = relationship("Site", back_populates="recensements")


class PlainteMgp(Base):
    __tablename__ = "plainte_mgp"

    id = Column(Integer, primary_key=True)
    site_id = Column(Integer, ForeignKey("site.id", ondelete="SET NULL"))
    objet = Column(Text, nullable=False)
    plaignant = Column(String(255))
    date_depot = Column(Date)
    statut_traitement = Column(String(50))
    date_resolution = Column(Date)
    commentaire = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    site = relationship("Site", back_populates="plaintes")


class DocumentSource(Base):
    __tablename__ = "document_source"

    id = Column(Integer, primary_key=True)
    fichier = Column(String(255), nullable=False)
    onglet = Column(String(255))
    date_document = Column(Date)
    entite = Column(String(50))
    entite_id = Column(Integer)
    description = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


# ---------------------------------------------------------------------------
# Securite / parametres
# ---------------------------------------------------------------------------
class AppUser(Base):
    __tablename__ = "app_user"

    id = Column(Integer, primary_key=True)
    username = Column(String(80), nullable=False, unique=True)
    password_hash = Column(String(255), nullable=False)
    nom_complet = Column(String(150))
    email = Column(String(150))
    role = Column(String(30), nullable=False, default="LECTEUR")
    organisation = Column(String(80))
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    last_login = Column(DateTime(timezone=True))


class AuditLog(Base):
    __tablename__ = "audit_log"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("app_user.id", ondelete="SET NULL"))
    username = Column(String(80))
    action = Column(String(30), nullable=False)
    entite = Column(String(50), nullable=False)
    entite_id = Column(Integer)
    details = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class Parametre(Base):
    __tablename__ = "parametre"

    cle = Column(String(80), primary_key=True)
    valeur = Column(String(255))
    description = Column(Text)
