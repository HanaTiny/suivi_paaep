"""Import en ligne de commande des classeurs de suivi foncier PAAEP.

Usage (depuis backend/) :
    .venv\\Scripts\\python.exe -m app.import_foncier [fichier1.xlsx fichier2.xlsx]

Sans argument, importe les deux classeurs par defaut du dossier Telechargements.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

from .database import SessionLocal
from .services.import_foncier import import_workbook

DEFAUT = [
    Path(r"D:\gitPAAEP\Documents sources\PAAEP_Suivi_Foncier_Sites_Parcelles_PAP.xlsx"),
    Path(r"D:\gitPAAEP\Documents sources\PAAEP_Simulation_Fonciere_Mahajanga.xlsx"),
    Path(r"D:\gitPAAEP\Documents sources\PAAEP-Planning et DAO stratégiques (27 juillet 2026).xlsx"),
]


def main(argv: list[str]) -> int:
    paths = [Path(p) for p in argv] if argv else DEFAUT
    db = SessionLocal()
    try:
        for path in paths:
            if not path.exists():
                print(f"[SKIP] introuvable : {path}")
                continue
            content = path.read_bytes()
            result = import_workbook(db, path.name, content)
            print(
                f"[OK] {result['fichier']} -> sites={result['sites']} "
                f"parcelles={result['parcelles']} paps={result['paps']} "
                f"daos={result.get('daos', 0)} onglets={result['onglets']}"
            )
    finally:
        db.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
