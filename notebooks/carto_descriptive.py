import sys 
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path 
from matplotlib.patches import Patch


RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE))


from utils.s3 import lire_csv_s3, ecrire_csv_s3, lister_s3, lire_geo_s3 

# CROISER LES DONNÉES

def preparer_carte(): 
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
    #     bv_resultats = bv.merge(resultats_paris, on="cle_bv", how="left", validate="one_to_one")
    secteur_resultats = secteur.merge(resultats_paris, on="cle_bv", how="left", validate="one_to_one")
    # Bureau spécial n° 99 : zone factice de 1 m², 35 votants pour 1 133 inscrits (~3 %).
    # Ce n'est pas un bureau de quartier : on l'exclut.
    secteur_resultats = secteur_resultats[secteur_resultats["cle_bv"] != "15-99"].copy()


    #   Les chiffres sont lus en texte : on convertit ceux dont on a besoin 
    for col in ["Inscrits", "Votants", "Exprimés"]:
        secteur_resultats[col] = pd.to_numeric(secteur_resultats[col])

    # print(f"{secteur_resultats['Inscrits'].notna().sum()} bureaux appariés sur {len(secteur_resultats)}")
    carte_res_sec = secteur_resultats.to_crs(2154)

    return carte_res_sec 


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


# DESSINER LA CARTE DE PARTICIPATION

def carte_participation(carte_res_sec, ax=None):
    """Dessine la participation par bureau de vote.
    carte_res_sec : le GeoDataFrame renvoyé par preparer_carte()
    ax            : (facultatif) zone de graphique existante, pour placer la carte dans une figure"""
    carte = carte_res_sec.copy()                       # on ne modifie pas le tableau d'origine
    carte["participation"] = carte["Votants"] / carte["Inscrits"] * 100

    if ax is None:                                     # pas de zone fournie : on crée une figure
        fig, ax = plt.subplots(figsize=(10, 8))

    # Chaque bureau est colorié selon sa participation (clair = faible, foncé = forte)
    carte.plot(column="participation", cmap="Blues", legend=True, ax=ax,
               edgecolor="white", linewidth=0.2,
               legend_kwds={"label": "Participation (%)", "shrink": 0.6})

    # Limites des arrondissements par-dessus, pour se repérer
    carte.dissolve("arrondissement").boundary.plot(ax=ax, color="#333333", linewidth=0.8)

    ax.set_axis_off()                                  # pas d'axes de coordonnées
    ax.set_title("Participation par bureau de vote, municipales 2026 à Paris", loc="left")
    return ax


# DESSINER CARTE VOTE GRÉGOIRE 

def carte_EG(carte_res_sec, ax=None): 
    """ Dessine le vote pour EG par bureau de vote. 
        carte_res_sec : le GeoDataFrame renvoyé par preparer_carte()
        ax            : (facultatif) zone de graphique existante, pour placer la carte dans une figure"""
    carte = carte_res_sec.copy()
    carte["voix_EG"] = pd.to_numeric(carte["% Voix/inscrits 1"].str.replace(",", ".").str.replace("%", ""))
    if ax is None:
         fig, ax = plt.subplots(figsize=(10, 8))
    carte.plot(column="voix_EG", cmap="Reds", legend=True, ax=ax, edgecolor="white", linewidth=0.2, legend_kwds={"label": "Voix pour EG (%)", "shrink": 0.6})
    carte.dissolve("arrondissement").boundary.plot(ax=ax, color="#333333", linewidth=0.8)
    ax.set_axis_off()                                  # pas d'axes de coordonnées
    ax.set_title("Voix pour Émmanuel Grégoire (% des inscrits) par bureau de vote, municipales 2026 à Paris", loc="left")
    return ax

def carte_EG_60(carte_res_sec, ax=None): 
    """ Dessine le vote pour EG par bureau de vote, gradient 60% """
    carte = carte_res_sec.copy()
    carte["voix_EG"] = pd.to_numeric(carte["% Voix/inscrits 1"].str.replace(",", ".").str.replace("%", ""))
    if ax is None:
         fig, ax = plt.subplots(figsize=(10, 8))
    carte.plot(column="voix_EG", cmap="Reds", vmin=0, vmax=60, legend=True, ax=ax, edgecolor="white", linewidth=0.2, legend_kwds={"label": "Voix pour EG (%)", "orientation" : "horizontal", "shrink": 0.6, "pad" :0.02})
    carte.dissolve("arrondissement").boundary.plot(ax=ax, color="#333333", linewidth=0.8)
    ax.set_axis_off()                                  # pas d'axes de coordonnées
    ax.set_title("Voix pour Émmanuel Grégoire (% des inscrits)", loc="left")
    return ax
 
# DESSINER CARTE VOTE CHIKOUROU 

def carte_SC(carte_res_sec, ax=None):
    """ Dessine le vote pour SC par bureau de vote. """
    carte = carte_res_sec.copy()
    carte["voix_SC"] = pd.to_numeric(carte["% Voix/inscrits 3"].str.replace(",",".").str.replace("%",""))
    if ax is None: 
        fig, ax = plt.subplots(figsize=(10, 8))
    carte.plot(column="voix_SC", cmap="Purples", legend=True, ax=ax, edgecolor="white", linewidth=0.2, legend_kwds={"label": "Voix pour SC (%)", "shrink":0.6})
    carte.dissolve("arrondissement"). boundary.plot(ax=ax, color="#333333", linewidth=0.8)
    ax.set_axis_off()
    ax.set_title ("Voix pour Sophia Chikirou (% des inscrits) par bureau de vote, municipales 2026 à Paris", loc="left")
    return ax

def carte_SC_60(carte_res_sec, ax=None):
    """ Dessine le vote pour SC, mais avec un gradient de couleur sur 60 pour pv comparer entre candidats"""
    carte = carte_res_sec.copy()
    carte["voix_SC"] = pd.to_numeric(carte["% Voix/inscrits 3"].str.replace(",",".").str.replace("%",""))
    if ax is None: 
        fig, ax = plt.subplots(figsize=(10, 8))
    carte.plot(column="voix_SC", cmap="Purples", vmin=0, vmax= 60, legend=True, ax=ax, edgecolor="white", linewidth=0.2,
    legend_kwds={"label": "Voix pour SC (%)", "orientation":"horizontal", "shrink":0.6, "pad": 0.02 })
    carte.dissolve("arrondissement"). boundary.plot(ax=ax, color="#333333", linewidth=0.8)
    ax.set_axis_off()
    ax.set_title ("Voix pour Sophia Chikirou (% des inscrits)", loc="left")
    return ax


# DESSINER CARTE VOTE DATI 

def carte_RD(carte_res_sec, ax=None):
    """Dessine le vote pour RD par bureau de vote.
    carte_res_sec : le GeoDataFrame renvoyé par preparer_carte()
    ax            : (facultatif) zone de graphique existante, pour placer la carte dans une figure"""
    carte = carte_res_sec.copy()
    carte["voix_RD"] = pd.to_numeric(carte["% Voix/inscrits 2"].str.replace(",", ".").str.replace("%", ""))

    if ax is None:
        fig, ax = plt.subplots(figsize=(10, 8))

    carte.plot(column="voix_RD", cmap="PuBu", legend=True, ax=ax,
               edgecolor="white", linewidth=0.2,
               legend_kwds={"label": "Voix pour RD (% des inscrits)", "shrink": 0.6})
    carte.dissolve("arrondissement").boundary.plot(ax=ax, color="#333333", linewidth=0.8)
    ax.set_axis_off()
    ax.set_title("Voix pour Rachida Dati (% des inscrits) par bureau de vote, municipales 2026 à Paris", loc="left")
    return ax

def carte_RD_60(carte_res_sec, ax=None):
    """Dessine le vote pour RD par bureau de vote gradient sur 60 """
    carte = carte_res_sec.copy()
    carte["voix_RD"] = pd.to_numeric(carte["% Voix/inscrits 2"].str.replace(",", ".").str.replace("%", ""))

    if ax is None:
        fig, ax = plt.subplots(figsize=(10, 8))

    carte.plot(column="voix_RD", cmap="PuBu", vmin=0, vmax=60, legend=True, ax=ax,
               edgecolor="white", linewidth=0.2,
               legend_kwds={"label": "Voix pour RD (% des inscrits)", "orientation":"horizontal", "shrink": 0.6, "pad": 0.02})
    carte.dissolve("arrondissement").boundary.plot(ax=ax, color="#333333", linewidth=0.8)
    ax.set_axis_off()
    ax.set_title("Voix pour Rachida Dati (% des inscrits)", loc="left")
    return ax



### CARTES GAGNANT PAR BV 

# 3 candidats
# DESSINER CARTE DE LA LISTE ARRIVÉE EN TÊTE

def carte_gagnant(carte_res_sec, ax=None):
    """Dessine, pour chaque bureau de vote, la liste arrivée en tête entre EG, RD et SC."""
    carte = carte_res_sec.copy()

    # Les voix de chaque liste, converties en nombres
    carte["EG"] = pd.to_numeric(carte["Voix 1"])
    carte["RD"] = pd.to_numeric(carte["Voix 2"])
    carte["SC"] = pd.to_numeric(carte["Voix 3"])

    # Pour chaque bureau, le nom de la colonne qui a le plus de voix : "EG", "RD" ou "SC"
    carte["gagnant"] = carte[["EG", "RD", "SC"]].idxmax(axis=1)

    # Une couleur par liste, cohérente avec les autres cartes
    couleurs = {"EG": "#d62728", "RD": "#1f4e9c", "SC": "#7b3294"}

    if ax is None:
        fig, ax = plt.subplots(figsize=(10, 8))

    carte.plot(color=carte["gagnant"].map(couleurs), ax=ax, edgecolor="white", linewidth=0.2)
    carte.dissolve("arrondissement").boundary.plot(ax=ax, color="#333333", linewidth=0.8)

    # Légende faite à la main : un carré de couleur par liste
    legende = [Patch(color=couleurs["EG"], label="Emmanuel Grégoire"),
               Patch(color=couleurs["RD"], label="Rachida Dati"),
               Patch(color=couleurs["SC"], label="Sophia Chikirou")]
    ax.legend(handles=legende, title="Liste en tête", loc="lower left")

    ax.set_axis_off()
    ax.set_title("Liste arrivée en tête par bureau de vote, municipales 2026 à Paris", loc="left")
    return ax

# avec abstentionnisme 

# DESSINER CARTE DE LA LISTE EN TÊTE, ABSTENTION COMPRISE

def carte_gagnant_abs(carte_res_sec, ax=None):
    """Dessine, pour chaque bureau, qui arrive en tête entre EG, RD, SC et l'abstention (en % des inscrits)."""
    carte = carte_res_sec.copy()

    # Tout en % des inscrits : on enlève la virgule et le % puis on convertit en nombre
    carte["EG"] = pd.to_numeric(carte["% Voix/inscrits 1"].str.replace(",", ".").str.replace("%", ""))
    carte["RD"] = pd.to_numeric(carte["% Voix/inscrits 2"].str.replace(",", ".").str.replace("%", ""))
    carte["SC"] = pd.to_numeric(carte["% Voix/inscrits 3"].str.replace(",", ".").str.replace("%", ""))
    carte["ABS"] = pd.to_numeric(carte["% Abstentions"].str.replace(",", ".").str.replace("%", ""))

    # Pour chaque bureau, la colonne la plus élevée : "EG", "RD", "SC" ou "ABS"
    carte["gagnant"] = carte[["EG", "RD", "SC", "ABS"]].idxmax(axis=1)

    # Une couleur par cas ; jaune si l'abstention dépasse tous les candidats
    couleurs = {"EG": "#d62728", "RD": "#1f4e9c", "SC": "#7b3294", "ABS": "#f2c80f"}

    if ax is None:
        fig, ax = plt.subplots(figsize=(10, 8))

    carte.plot(color=carte["gagnant"].map(couleurs), ax=ax, edgecolor="white", linewidth=0.2)
    carte.dissolve("arrondissement").boundary.plot(ax=ax, color="#333333", linewidth=0.8)

    legende = [Patch(color=couleurs["EG"], label="Emmanuel Grégoire"),
               Patch(color=couleurs["RD"], label="Rachida Dati"),
               Patch(color=couleurs["SC"], label="Sophia Chikirou"),
               Patch(color=couleurs["ABS"], label="Abstention")]
    ax.legend(handles=legende, title="En tête", loc="lower left")

    ax.set_axis_off()
    ax.set_title("En tête par bureau de vote, abstention comprise, municipales 2026 à Paris", loc="left")
    return ax






