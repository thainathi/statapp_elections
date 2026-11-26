import sys 
import pandas as pd
from pathlib import Path 

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE))


from utils.s3 import lire_csv_s3, ecrire_csv_s3, lister_s3, lire_geo_s3 

lister_s3()
resultats = lire_csv_s3("municipales-2026-resultats-bureau-de-vote-2026-03-23-16h15.csv", sep=";", dtype =str)
bv = lire_geo_s3("bureaux_votes_2026.geojson")
print(resultats.head(3))
print(resultats.columns.tolist())
print(bv.head(3))
print(bv.columns.tolist())


# deux manières différentes d'identifier les bv donc il faut harmoniser

# --- Résultats : on garde Paris, puis clé "arrondissement-numéro" à partir de Code BV ---
resultats_paris = resultats[resultats["Code département"].str.strip() == "75"].copy()
code = resultats_paris["Code BV"].str.strip().str.zfill(4)        # "101" -> "0101" par sécurité
resultats_paris["cle_bv"] = code.str[:2] + "-" + code.str[2:]      # "0440" -> "04-40"

# --- Géographie : même clé à partir de id_bv ("4-40") ---
morceaux = bv["id_bv"].str.split("-", expand=True)                 # colonne 0 = arrondissement, 1 = numéro
bv["cle_bv"] = morceaux[0].str.zfill(2) + "-" + morceaux[1].str.zfill(2)   # "4-40" -> "04-40"

# --- Croisement : on part de bv pour garder la géométrie ---
bv_resultats = bv.merge(resultats_paris, on="cle_bv", how="left", validate="one_to_one")

# --- Vérification ---
non_apparies = bv_resultats["Inscrits"].isna()
print(f"{(~non_apparies).sum()} bureaux appariés sur {len(bv)}")
print(bv_resultats.loc[non_apparies, ["id_bv", "lib", "adresse"]])



