import sys 
import pandas as pd
import geopandas as gpd

import matplotlib.pyplot as plt
from pathlib import Path 
from matplotlib.patches import Patch
from shapely.geometry import box 



RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE))


from utils.s3 import DOSSIER_S3, lire_csv_s3, ecrire_csv_s3, lister_s3, lire_geo_s3, fs



# FILOSOFI 

def prep_filosofi():
    """ Carreaux Filosofi 2019 de 200 m : garder Paris uniquement, ttes les colonnes, 
    nb convertis, carrés dessinés."""

# lire le fichier et garder que paris 
    morceaux = []
    with fs.open(f"{DOSSIER_S3}/carreaux_200m_met.csv") as f : 
        for bloc in pd.read_csv(f, sep=",", dtype=str, chunksize=200_000) : 
            code = bloc["lcog_geo"].str.strip()
            morceaux.append(bloc[code.str.startswith(("75056", "751"))])
    filo = pd.concat(morceaux, ignore_index=True) 

# convertir en nb ttes les colonnes, sauf les identifiants
    colonnes_texte = ["idcar_200m", "idcar_1km", "idcar_nat", "lcog_geo"]
    for col in filo.columns:
         if col not in colonnes_texte:
            filo[col] = pd.to_numeric(filo[col])

# variables utiles de base : 
    filo["part_pauv"] = filo["men_pauv"] / filo["men"] * 100        # % de ménages pauvres
    filo["part_soc"] = filo["log_soc"] / filo["men"] * 100          # % en logement social
    filo["part_prop"] = filo["men_prop"] / filo["men"] * 100        # % de propriétaires
    filo["niv_vie_moyen"] = filo["ind_snv"] / filo["ind"]           # niveau de vie moyen (€ par an)

# fabriquer les carrés à partir de l'identifiant "CRS3035RES200mN2029800E4252400"
    nord = pd.to_numeric(filo["idcar_200m"].str.extract(r"N(\d+)")[0])   # coordonnée y du coin en bas à gauche
    est = pd.to_numeric(filo["idcar_200m"].str.extract(r"E(\d+)")[0])    # coordonnée x du coin en bas à gauche
    carres = [box(e, n, e + 200, n + 200) for e, n in zip(est, nord)]     # carré de 200 m de côté

    filo_paris = gpd.GeoDataFrame(filo, geometry=carres, crs=3035).to_crs(2154)
    return filo_paris


def carte_menages_pauvres(filo_paris, carte_res_sec, ax=None):
    """Part de ménages pauvres par carreau de 200 m à Paris."""
    if ax is None:
        fig, ax = plt.subplots(figsize=(10, 8))

    filo_paris.plot(column="part_pauv", cmap="YlOrRd", legend=True, ax=ax,
                    scheme="UserDefined", classification_kwds={"bins":[5, 10, 15, 20, 25, 30, 40, 50]},
                    legend_kwds={"title": "Ménages pauvres (%)", "loc": "lower left", "fmt": "{:.0f}"})
    carte_res_sec.dissolve("arrondissement").boundary.plot(ax=ax, color="#333333", linewidth=0.8)
    ax.set_axis_off()
    ax.set_title("Part de ménages pauvres par carreau de 200 m, Paris (Filosofi 2019)", loc="left")
    return ax

# une fonction générique pour cartes
def carte_filo(filo_paris, carte_res_sec, colonne, bornes, titre, legende, cmap="YlOrRd", fmt="{:.0f}", ax=None):
    """Dessine une variable Filosofi par carreau de 200 m, en classes.
    colonne : nom de la colonne à cartographier (ex. "part_soc")
    bornes  : limites des classes (ex. [10, 20, 30])
    titre   : titre de la carte ; legende : titre de la légende
    cmap    : palette de couleurs ; fmt : format des nombres dans la légende"""
    if ax is None:
        fig, ax = plt.subplots(figsize=(10, 8))

    filo_paris.plot(column=colonne, cmap=cmap, legend=True, ax=ax,
                    scheme="UserDefined", classification_kwds={"bins": bornes},
                    edgecolor="none",
                    legend_kwds={"title": legende, "loc": "lower left", "fmt": fmt})
    carte_res_sec.dissolve("arrondissement").boundary.plot(ax=ax, color="#333333", linewidth=0.8)
    ax.set_axis_off()
    ax.set_title(titre, loc="left")
    return ax







