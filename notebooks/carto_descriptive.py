import sys 
import pandas as pd
from pathlib import Path 

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE))


from utils.s3 import lire_csv_s3, ecrire_csv_s3, lister_s3, lire_geo_s3 

lister_s3()
resultats = lire_csv_s3("municipales-2026-resultats-bureau-de-vote-2026-03-23-16h15.csv", sep=";", dtype =str)
bv = lire_geo_s3("bureaux_votes_2026.geojson")
secteur = lire_geo_s3("secteurs-des-bureaux-de-vote-2026.geojson")


# Regarder la tête des données 

# print(resultats.head(3))
# print(resultats.columns.tolist())

# print(bv.head(3))
# print(bv.columns.tolist())

# print(secteur.head(3))
# print(secteur.columns.tolist())

# deux manières différentes d'identifier les bv donc il faut harmoniser


# Dans resultats, pour Paris (code département = 75), le bureau est identifié par Code BV avec les 
# deux premières chiffres l'arrondissement et les deux derniers le numéro du bureau dans l'arrondissement 
# Dans bv, num_bv contient seulement le numéro du bureau sans arrondissement, en revanche id_bv contient arrondissement et numéro (4-40) 

# resultats : on garde Paris, puis clé "arrondissement-numéro" à partir de Code BV ---
resultats_paris = resultats[resultats["Code département"].str.strip() == "75"].copy()
code = resultats_paris["Code BV"].str.strip().str.zfill(4)        # "101" -> "0101" par sécurité
resultats_paris["cle_bv"] = code.str[:2] + "-" + code.str[2:]      # "0440" -> "04-40"

# bv : même clé à partir de id_bv ("4-40") ---
morceaux = bv["id_bv"].str.split("-", expand=True)                 # colonne 0 = arrondissement, 1 = numéro
bv["cle_bv"] = morceaux[0].str.zfill(2) + "-" + morceaux[1].str.zfill(2)   # "4-40" -> "04-40"

# secteur : même clé à partir de "identifiant du bureau de vote"
bout = secteur["id_bv"].str.split("-", expand=True)                 # colonne 0 = arrondissement, 1 = numéro
secteur["cle_bv"] = bout[0].str.zfill(2) + "-" + bout[1].str.zfill(2)   # "4-40" -> "04-40"


# Croisement1 : on en fait 2 // une fois resultats-bv et une fois resultats-secteurs
bv_resultats = bv.merge(resultats_paris, on="cle_bv", how="left", validate="one_to_one")

secteur_resultats = secteur.merge(resultats_paris, on="cle_bv", how="left", validate="one_to_one")

# print(f"{secteur_resultats['Inscrits'].notna().sum()} bureaux appariés sur {len(secteur_resultats)}")
carte_res_sec = secteur_resultats.to_crs(2154)


# --- Vérification ---

# 1 pour bv-resultats

#non_apparies_bv = bv_resultats["Inscrits"].isna()
#print(f"{(~non_apparies_bv).sum()} bureaux appariés sur {len(bv)}")
# print(bv_resultats.loc[non_apparies_bv, ["id_bv", "lib", "adresse"]])

# Le code renvoie : 902 bureaux appariés sur 903
# id_bv                 lib           adresse
# 554  4-99  ACADÉMIE DU CLIMAT  2 PLACE BAUDOYER
# qd on regarde les resultats du bureau de vote c'est trop bizarre, il y a 35 votants
# ça n'a pas l'air d'être un bureau de vote normal - faut-il l'inclure ? 

# pour secteur-résultats
# non_apparies_secteur = secteur_resultats["Inscrits"].isna()
# print(f"{(~non_apparies_secteur).sum()} secteurs appariés sur {len(secteur)}")
