# -*- coding: utf-8 -*-
"""
Brief 3 - Retours produits : script de vérification

Ce fichier reprend TOUT le code du notebook Brief3_Retours_Produits.ipynb,
dans le même ordre. 

    python Brief3_script_verification.py

(à lancer depuis le dossier du projet ; chaque graphique s'ouvre dans une
fenêtre, il faut la fermer pour passer à la suite)
"""


# ============================================================
# Étape 1 · Cadrer
# ============================================================

# ---- 1.2 Les questions d'analyse et leurs indicateurs ----

# ---- 1.3 Les fichiers et colonnes utiles ----

# ---- 1.4 Chargement des données ----

# pandas est la librairie qui permet de lire et manipuler des tableaux de données
import pandas as pd

# On charge les 3 fichiers dont on a besoin pour le brief 3
clients = pd.read_csv("Donnees_projet_enseigne_B/clients.csv", sep=";", encoding="utf-8")
commandes = pd.read_csv("Donnees_projet_enseigne_B/commandes.csv", sep=";", encoding="utf-8")
lignes_commande = pd.read_csv("Donnees_projet_enseigne_B/lignes_commande.csv", sep=";", encoding="utf-8")

print("clients :", len(clients), "lignes")
print("commandes :", len(commandes), "lignes")
print("lignes_commande :", len(lignes_commande), "lignes")

# ---- 1.5 Minimisation RGPD ----

# On supprime les données personnelles (RGPD) et les colonnes inutiles pour le brief 3
colonnes_a_supprimer = ["prenom", "nom", "email", "telephone",
                        "genre", "ville", "type_peau",
                        "carte_fidelite", "date_adhesion_fidelite", "niveau_fidelite",
                        "optin_email", "optin_sms"]
clients = clients.drop(columns=colonnes_a_supprimer)

# Même chose pour les commandes : on enlève les frais de livraison
commandes = commandes.drop(columns=["frais_livraison"])

# On vérifie ce qui reste
print("Colonnes gardées dans clients :", list(clients.columns))
print("Colonnes gardées dans commandes :", list(commandes.columns))

# Un premier coup d'oeil aux données pour vérifier que tout est bien chargé
clients.head()

commandes.head()

lignes_commande.head()

# ============================================================
# Étape 2 · Préparer les données
# ============================================================

# ---- 2.1 Le diagnostic ----

# object = texte. On repère tout de suite un problème : montant_ttc est du TEXTE au lieu d'un nombre !
print(commandes.dtypes)

print("--- Manquants dans commandes ---")
print(commandes.isna().sum())
print()
print("--- Manquants dans clients ---")
print(clients.isna().sum())
print()
print("--- Manquants dans lignes_commande ---")
print(lignes_commande.isna().sum())

print("Doublons dans commandes :", commandes.duplicated().sum())
print("Doublons dans clients :", clients.duplicated().sum())
print("Doublons dans lignes_commande :", lignes_commande.duplicated().sum())

# La colonne la plus importante de notre brief : le statut de la commande
print("--- statut ---")
print(commandes["statut"].value_counts())
print()
print("--- canal_commande ---")
print(commandes["canal_commande"].value_counts())

print("--- magasin ---")
print(commandes["magasin"].value_counts())
print()
print("--- canal_acquisition ---")
print(clients["canal_acquisition"].value_counts())

# Les notes doivent être entre 1 et 5
print("--- note_satisfaction ---")
print(commandes["note_satisfaction"].value_counts())
print()
# Un délai de livraison négatif est impossible
print("Délais de livraison négatifs :", (commandes["delai_livraison_jours"] < 0).sum())
print("Délais de livraison de plus de 30 jours :", (commandes["delai_livraison_jours"] > 30).sum())

# Cohérence entre les fichiers : est-ce que tout se recoupe bien ?
print("Commandes sans client_id :", commandes["client_id"].isna().sum())

client_inconnu = commandes["client_id"].notna() & ~commandes["client_id"].isin(clients["client_id"])
print("Commandes avec un client_id absent du fichier clients :", client_inconnu.sum())

sans_produit = ~commandes["commande_id"].isin(lignes_commande["commande_id"])
print("Commandes sans aucune ligne produit :", sans_produit.sum())

# Regardons ces commandes sans produit : ce sont des commandes de test !
commandes[sans_produit]

# ---- Résumé du diagnostic ----

# ---- 2.2 Le nettoyage, règle par règle ----

nb_avant = len(commandes)
commandes = commandes.drop_duplicates()
print("Règle 1 : doublons supprimés :", nb_avant - len(commandes), "lignes")

est_un_test = commandes["commande_id"].str.startswith("CT")
print("Règle 2 : commandes de test supprimées :", est_un_test.sum(), "lignes")
commandes = commandes[~est_un_test].copy()   # .copy() évite un avertissement de pandas

avec_virgule = commandes["montant_ttc"].str.contains(",")
print("Règle 3 : montants écrits avec une virgule :", avec_virgule.sum(), "lignes")

# On remplace la virgule par un point, puis on convertit en nombre
commandes["montant_ttc"] = commandes["montant_ttc"].str.replace(",", ".").astype(float)
print("Nouveau type de montant_ttc :", commandes["montant_ttc"].dtype)

montant_aberrant = (commandes["montant_ttc"] < 0) | (commandes["montant_ttc"] > 5000)
print("Règle 4 : montants aberrants passés en manquant :", montant_aberrant.sum(), "lignes")
commandes.loc[montant_aberrant, "montant_ttc"] = None

# Combien de retours si on ne corrigeait pas ?
print("Retours comptés SANS correction :", (commandes["statut"] == "Retournée").sum())

# On met tout en minuscules, puis on regroupe en 3 modalités propres
commandes["statut"] = commandes["statut"].str.lower().str.strip()
commandes["statut"] = commandes["statut"].replace({
    "livrée": "Livrée", "livree": "Livrée",
    "retournée": "Retournée", "retournee": "Retournée", "retour": "Retournée",
    "annulée": "Annulée", "annulee": "Annulée"
})

print("Retours comptés APRÈS correction :", (commandes["statut"] == "Retournée").sum())
print()
print(commandes["statut"].value_counts())

commandes["canal_commande"] = commandes["canal_commande"].str.lower().str.strip()
commandes["canal_commande"] = commandes["canal_commande"].replace({
    "magasin": "Magasin",
    "site": "Site", "site web": "Site",
    "appli": "Appli", "application": "Appli", "app": "Appli"
})
print(commandes["canal_commande"].value_counts())

en_majuscules = commandes["magasin"].notna() & (commandes["magasin"] != commandes["magasin"].str.title())
print("Règle 7 : noms de magasins corrigés :", en_majuscules.sum(), "lignes")

commandes["magasin"] = commandes["magasin"].str.title()
print(commandes["magasin"].value_counts())

note_hors_echelle = commandes["note_satisfaction"].notna() & ~commandes["note_satisfaction"].between(1, 5)
print("Règle 8 : notes hors échelle passées en manquant :", note_hors_echelle.sum(), "lignes")
commandes.loc[note_hors_echelle, "note_satisfaction"] = None

delai_impossible = (commandes["delai_livraison_jours"] < 0) | (commandes["delai_livraison_jours"] > 30)
print("Règle 9 : délais impossibles passés en manquant :", delai_impossible.sum(), "lignes")
commandes.loc[delai_impossible, "delai_livraison_jours"] = None

# La date de commande est toujours au même format, conversion directe
commandes["date_commande"] = pd.to_datetime(commandes["date_commande"])

# Pour la date d'inscription, on essaie les 2 formats l'un après l'autre
format_international = pd.to_datetime(clients["date_inscription"], format="%Y-%m-%d", errors="coerce")
format_francais = pd.to_datetime(clients["date_inscription"], format="%d/%m/%Y", errors="coerce")
print("Règle 10 : dates au format français converties :", format_francais.notna().sum(), "lignes")

# On prend le format international, et quand il est vide on complète avec le format français
clients["date_inscription"] = format_international.fillna(format_francais)
print("Dates d'inscription encore manquantes :", clients["date_inscription"].isna().sum())

clients["date_naissance"] = pd.to_datetime(clients["date_naissance"], errors="coerce")

# Âge à la fin de la période étudiée (31 décembre 2025)
clients["age"] = (pd.Timestamp("2025-12-31") - clients["date_naissance"]).dt.days / 365
clients["age"] = clients["age"].round()

age_impossible = clients["age"].notna() & ((clients["age"] < 15) | (clients["age"] > 100))
print("Règle 11 : âges impossibles passés en manquant :", age_impossible.sum(), "lignes")
clients.loc[age_impossible, "age"] = None

categorie_manquante = lignes_commande["categorie"].isna()
print("Règle 12 : catégories manquantes :", categorie_manquante.sum(), "lignes")

# On construit un annuaire produit -> catégorie à partir des lignes bien remplies
annuaire_categories = lignes_commande.dropna(subset=["categorie"]).drop_duplicates("produit_id").set_index("produit_id")["categorie"]

# Et on l'utilise pour remplir les trous
lignes_commande.loc[categorie_manquante, "categorie"] = lignes_commande.loc[categorie_manquante, "produit_id"].map(annuaire_categories)
print("Catégories encore manquantes après correction :", lignes_commande["categorie"].isna().sum())

clients["canal_acquisition"] = clients["canal_acquisition"].str.strip().str.lower()
clients["canal_acquisition"] = clients["canal_acquisition"].replace({
    "magasin": "Magasin",
    "google ads": "Google Ads", "googleads": "Google Ads",
    "instagram": "Instagram", "insta": "Instagram",
    "tiktok": "TikTok", "tik tok": "TikTok",
    "site direct": "Site direct",
    "parrainage": "Parrainage"
})
clients["canal_acquisition"] = clients["canal_acquisition"].fillna("Inconnu")
print(clients["canal_acquisition"].value_counts())

commande_anonyme = commandes["client_id"].isna()
client_inconnu = commandes["client_id"].notna() & ~commandes["client_id"].isin(clients["client_id"])
print("Commandes anonymes (gardées, hors analyses clients) :", commande_anonyme.sum())
print("Commandes avec client absent du fichier (gardées, hors analyses clients) :", client_inconnu.sum())

# ---- 2.3 Le journal de préparation ----

# ---- 2.4 Bilan après préparation ----

print("Après préparation :")
print("clients :", len(clients), "lignes")
print("commandes :", len(commandes), "lignes")
print("lignes_commande :", len(lignes_commande), "lignes")
print()

taux_retour = (commandes["statut"] == "Retournée").sum() / len(commandes) * 100
print("Premier chiffre propre : taux de retour =", round(taux_retour, 1), "%")

# ============================================================
# Étape 3 · Explorer
# ============================================================

# matplotlib sert à tracer les graphiques
import matplotlib.pyplot as plt

# Colonne pratique : 1 si la commande est retournée, 0 sinon.
# Astuce : la MOYENNE de cette colonne donne directement le taux de retour !
commandes["retournee"] = (commandes["statut"] == "Retournée").astype(int)

# L'année de la commande, pour comparer 2024 et 2025
commandes["annee"] = commandes["date_commande"].dt.year

# ---- 3.1 Question 1 : quel est le taux de retour, et combien de CA représente-t-il ? ----

# Répartition des statuts de commande (fréquences en %)
print((commandes["statut"].value_counts(normalize=True) * 100).round(1))
print()

# Description du montant : moyenne, médiane (50%), quartiles (25% et 75%)
print(commandes["montant_ttc"].describe().round(2))

# Histogramme du montant des commandes
plt.hist(commandes["montant_ttc"].dropna(), bins=40)
plt.title("Répartition du montant des commandes")
plt.xlabel("Montant (euros)")
plt.ylabel("Nombre de commandes")
plt.show()

taux_retour = commandes["retournee"].mean() * 100
print("Taux de retour global :", round(taux_retour, 1), "%")

ca_total = commandes.loc[commandes["statut"] != "Annulée", "montant_ttc"].sum()
ca_retourne = commandes.loc[commandes["statut"] == "Retournée", "montant_ttc"].sum()
print("Chiffre d'affaires 2024-2025 (hors annulées) :", round(ca_total), "euros")
print("Chiffre d'affaires parti en retours :", round(ca_retourne), "euros")
print("Soit", round(ca_retourne / ca_total * 100, 1), "% du chiffre d'affaires")

# Comparaison des deux années (N vs N-1)
print("Taux de retour par année (%) :")
print((commandes.groupby("annee")["retournee"].mean() * 100).round(1))

# Courbe mois par mois
taux_par_mois = commandes.groupby(commandes["date_commande"].dt.to_period("M"))["retournee"].mean() * 100
taux_par_mois.plot(kind="line", marker="o", figsize=(10, 4))
plt.title("Taux de retour mois par mois (2024-2025)")
plt.ylabel("Taux de retour (%)")
plt.xlabel("")
plt.show()

# On ajoute à chaque ligne de commande l'information "retournée ou pas"
fusion = lignes_commande.merge(commandes[["commande_id", "retournee"]], on="commande_id")

taux_par_categorie = (fusion.groupby("categorie")["retournee"].mean() * 100).sort_values()
print(taux_par_categorie.round(1))

taux_par_categorie.plot(kind="barh")
plt.title("Taux de retour par catégorie de produits")
plt.xlabel("Taux de retour (%)")
plt.show()

# Pour chaque produit : nombre de ventes, nombre de retours, taux de retour
par_produit = fusion.groupby("produit").agg(
    nb_ventes=("retournee", "size"),
    nb_retours=("retournee", "sum"))
par_produit["taux_retour_pct"] = (par_produit["nb_retours"] / par_produit["nb_ventes"] * 100).round(1)

print("Top 10 des produits au plus fort taux de retour :")
print(par_produit.sort_values("taux_retour_pct", ascending=False).head(10))

# Pattern Pareto : les retours sont-ils concentrés sur quelques produits ?
tri = par_produit.sort_values("nb_retours", ascending=False)
part_top10 = tri["nb_retours"].head(10).sum() / tri["nb_retours"].sum() * 100
print("Les 10 produits les plus retournés (sur", len(tri), "produits) concentrent", round(part_top10, 1), "% des retours")

# Zoom sur les 3 produits de teint, qui ont les pires taux
produits_teint = ["Correcteur", "Poudre matifiante", "Fond de teint"]
part_teint = par_produit.loc[produits_teint, "nb_retours"].sum() / par_produit["nb_retours"].sum() * 100
print("Les 3 produits de teint représentent à eux seuls", round(part_teint, 1), "% de tous les retours")

tri["nb_retours"].head(10).plot(kind="bar")
plt.title("Les 10 produits qui génèrent le plus de retours")
plt.ylabel("Nombre de retours")
plt.show()

# Tableau croisé : pour chaque canal, répartition des statuts en %
tableau_canal = pd.crosstab(commandes["canal_commande"], commandes["statut"], normalize="index") * 100
print(tableau_canal.round(1))

commandes["avec_promo"] = commandes["code_promo"].notna()
print("Taux de retour (%) selon la présence d'un code promo :")
print((commandes.groupby("avec_promo")["retournee"].mean() * 100).round(1))

commandes_clients = commandes.merge(clients, on="client_id")

# Taux de retour par tranche d'âge
commandes_clients["tranche_age"] = pd.cut(commandes_clients["age"],
                                          bins=[15, 25, 35, 45, 55, 100],
                                          labels=["15-25", "26-35", "36-45", "46-55", "56+"])
taux_par_age = commandes_clients.groupby("tranche_age", observed=True)["retournee"].mean() * 100
print("Taux de retour par tranche d'âge (%) :")
print(taux_par_age.round(1))

taux_par_age.plot(kind="bar")
plt.title("Taux de retour selon l'âge du client")
plt.ylabel("Taux de retour (%)")
plt.xlabel("")
plt.show()

# Ancienneté du client au moment de la commande (en années)
commandes_clients["anciennete"] = (commandes_clients["date_commande"] - commandes_clients["date_inscription"]).dt.days / 365
commandes_clients["tranche_anciennete"] = pd.cut(commandes_clients["anciennete"],
                                                 bins=[-1, 1, 2, 3, 10],
                                                 labels=["moins d'1 an", "1-2 ans", "2-3 ans", "3 ans et +"])
print("Taux de retour par ancienneté (%) :")
print((commandes_clients.groupby("tranche_anciennete", observed=True)["retournee"].mean() * 100).round(1))
print()
print("Taux de retour par canal d'acquisition (%) :")
print((commandes_clients.groupby("canal_acquisition")["retournee"].mean() * 100).round(1).sort_values(ascending=False))

# Nombre de retours par client
retours_par_client = commandes.dropna(subset=["client_id"]).groupby("client_id")["retournee"].sum()

# Règle de l'IQR : est atypique ce qui dépasse Q3 + 1,5 x (Q3 - Q1)
q1 = retours_par_client.quantile(0.25)
q3 = retours_par_client.quantile(0.75)
seuil = q3 + 1.5 * (q3 - q1)
print("Q1 =", q1, "| Q3 =", q3, "| seuil atypique =", seuil, "retours")

clients_atypiques = retours_par_client[retours_par_client > seuil]
print("Clients atypiques :", len(clients_atypiques), "sur", len(retours_par_client), "clients ayant commandé")
print("Part des retours faits par ces clients :", round(clients_atypiques.sum() / retours_par_client.sum() * 100, 1), "%")
print()
print("Les 5 plus gros retourneurs :")
print(clients_atypiques.sort_values(ascending=False).head(5))

print(commandes["note_satisfaction"].describe().round(2))
nb_notees = commandes["note_satisfaction"].notna().sum()
print()
print("Commandes notées :", nb_notees, "sur", len(commandes),
      "soit", round(nb_notees / len(commandes) * 100, 1), "%")

commandes["note_satisfaction"].value_counts().sort_index().plot(kind="bar")
plt.title("Répartition des notes de satisfaction")
plt.xlabel("Note (1 à 5)")
plt.ylabel("Nombre de commandes")
plt.show()

print(commandes.groupby("statut")["note_satisfaction"].agg(["mean", "count"]).round(2))

print("Corrélation entre délai de livraison et retour :",
      round(commandes["delai_livraison_jours"].corr(commandes["retournee"]), 3))
print("Corrélation entre délai de livraison et note :",
      round(commandes["delai_livraison_jours"].corr(commandes["note_satisfaction"]), 3))

# Date du premier retour de chaque client, et date de sa dernière commande
premier_retour = commandes[commandes["retournee"] == 1].groupby("client_id")["date_commande"].min()
derniere_commande = commandes.dropna(subset=["client_id"]).groupby("client_id")["date_commande"].max()

# Si la dernière commande est après le premier retour, le client a recommandé
rachat = (derniere_commande[premier_retour.index] > premier_retour).mean() * 100
print("Clients qui repassent commande après leur premier retour :", round(rachat, 1), "%")

# ============================================================
# Étape 4 · Recommander
# ============================================================

# ---- Insight 1 — Les produits de teint : le premier endroit où agir ----

# ---- Insight 2 — 145 clients font un tiers des retours ----

# ---- Insight 3 — Les achats d'impulsion des jeunes en promo ----

# ---- La limite principale de notre analyse ----

# ---- Conclusion pour la directrice marketing ----
