""" 
Accès au stockage S3 d'Onyxia 
"""

import os 
import pandas as pd 
import geopandas as gpd
import s3fs

DOSSIER_S3 = "nathaliethai"

fs = s3fs.S3FileSystem(client_kwargs={"endpoint_url": "https://" + os.environ["AWS_S3_ENDPOINT"]})

def lire_csv_s3(nom_fichier, **options):
    """Lit un CSV du dossier du projet sur le S3. Ex. : lire_csv_s3("vote.csv", sep=";")"""
    with fs.open(f"{DOSSIER_S3}/{nom_fichier}") as f:
        return pd.read_csv(f, **options)


def ecrire_csv_s3(df, nom_fichier):
    """Enregistre un tableau dans le dossier du projet sur le S3."""
    with fs.open(f"{DOSSIER_S3}/{nom_fichier}", "w") as f:
        df.to_csv(f, index=False)

def lire_geo_s3(nom_fichier):
    """Lit un fichier géographique (geojson, shapefile zippé...) du S3 en GeoDataFrame."""
    with fs.open(f"{DOSSIER_S3}/{nom_fichier}") as f:
        return gpd.read_file(f)


def lister_s3():
    """Affiche les fichiers du dossier du projet."""
    for chemin in fs.ls(DOSSIER_S3):
        print(chemin)


# Dans chaque script du projet écrire :

# import sys
# sys.path.insert(0, "..")          # remonte d'un dossier : la racine du projet
# from useful.s3 import lire_csv_s3, ecrire_csv_s3 
# lister_s3()
# df = lire_csv_s3("mon_fichier.csv")

# Ex : vote = lire_csv_s3("resultats_elections.csv, sep =";", dtype = str)
# Ex : ecrire_csv_s3(resultats, "resultats_poisson.csv")
