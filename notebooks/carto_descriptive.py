import sys 
from pathlib import Path 

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE))


from utils.s3 import lire_csv_s3, ecrire_csv_s3, lister_s3

lister_s3()
df = lire_csv_s3("municipales-2026-resultats-bureau-de-vote-2026-03-23-16h15.csv", sep=";", dtype =str)

print(df.head)




