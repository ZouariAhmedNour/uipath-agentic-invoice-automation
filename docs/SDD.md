# SDD – Robot de traitement des factures

*Solution Design Document, version 1.0. Le besoin métier est décrit dans le [PDD](PDD.md).*

## 1. Vue d'ensemble

Robot UiPath (Studio 2025.10, projet Process, expressions C#) qui lit les factures PDF d'un dossier, extrait leurs données (texte natif ou OCR), applique les règles métier, écrit un fichier de suivi, range les PDF et envoie un rapport.

```mermaid
flowchart TD
    I[Initialisation : Config.xlsx, référentiel, secrets] --> L[Pour chaque PDF du dossier d'entrée]
    L --> R[Read PDF Text dans un Retry Scope]
    R --> T{Texte natif ?}
    T -- non --> O[Read PDF With OCR : UiPath Document OCR]
    T -- oui --> E[ExtraireDonneesFacture.xaml]
    O --> E
    E --> G[AppliquerReglesMetier.xaml]
    G --> S[Ligne dans la table de résultats + rangement du PDF]
    S --> L
    L -- fin --> F[Suivi_Factures.xlsx + bilan + mail]
```

## 2. Architecture des workflows

| Fichier | Rôle | Arguments |
| --- | --- | --- |
| `Main.xaml` | Orchestration, Try Catch par facture et global | aucun |
| `Workflows/ExtraireDonneesFacture.xaml` | Extraction des 7 champs par regex ; `BusinessRuleException` si un montant manque | `in_strTexte` → `out_strFournisseur`, `out_strNumFacture`, `out_strDate`, `out_strNumCommande`, `out_decHT`, `out_decTVA`, `out_decTTC` |
| `Workflows/AppliquerReglesMetier.xaml` | Contrôles métier et décision | `in_strTexte`, `in_strNumCommande`, `in_decHT`, `in_decTVA`, `in_decTTC`, `in_dtFournisseurs`, `in_decSeuilValidation`, `in_decToleranceTTC` → `out_strStatut`, `out_strMotif` |

## 3. Entrées et sorties

| | Élément |
| --- | --- |
| Entrées | `Data/Factures_Entrantes/*.pdf`, `Data/Referentiel_Fournisseurs.xlsx`, `Data/Config.xlsx`, `Config_Secrets.xlsx` (optionnel) |
| Sorties | `Data/Sortie/Suivi_Factures.xlsx`, dossiers `Traitees`, `A_Valider`, `Exceptions`, mail de rapport |

## 4. Configuration (`Data/Config.xlsx`, feuille `Settings`)

| Clé | Rôle |
| --- | --- |
| DossierEntree | Dossier des PDF à traiter |
| DossierTraitees / DossierAValider / DossierExceptions | Dossiers de rangement |
| FichierReferentiel / FeuilleReferentiel | Référentiel fournisseurs |
| FichierSuivi | Fichier de suivi généré |
| FichierSecrets | Fichier local des secrets (SMTP, clé OCR), exclu de Git |
| SeuilValidation | Montant TTC au-delà duquel un humain valide (10000) |
| ToleranceTTC | Écart toléré entre HT + TVA et TTC (0.01) |

## 5. Extraction

- Fournisseur : première ligne non vide du document ; reconnaissance dans le référentiel par recherche insensible à la casse dans tout le texte.
- N° facture : `\b(?!PO-)[A-Z]{2,3}-\d[\d-]*\b` · date : `\d{2}/\d{2}/\d{4}` · n° commande : `PO-\d+`.
- Montants : libellé suivi de `([\d  ]+,\d{2})`, converti en `Decimal` avec la culture invariante (pas de `Double` pour l'argent).
- Les motifs s'appuient sur la forme des valeurs plutôt que sur leur position : ils fonctionnent sur les deux mises en page du jeu de test.

## 6. Gestion des erreurs

| Type | Exemple | Traitement | Destination |
| --- | --- | --- | --- |
| Métier | Montant introuvable | Pas de relance, statut EXCEPTION | Dossier Exceptions + suivi |
| Système | PDF corrompu, fichier verrouillé | 3 tentatives (Retry Scope, 5 s), puis ERREUR SYSTEME | Dossier Exceptions + log Error |
| Fatale | `Config.xlsx` introuvable | Log Fatal, arrêt contrôlé (Rethrow) | Job en échec |

Une erreur sur une facture n'arrête jamais le lot (Try Catch par facture).

## 7. Logs

Info pour le déroulé et les décisions, Warn pour les exceptions métier et les fonctionnalités non configurées, Error pour les erreurs système, Fatal pour l'arrêt. Aucun secret n'est journalisé.

## 8. Sécurité

Aucun identifiant dans le code ni dans Git : `Config_Secrets.xlsx` est exclu par `.gitignore` (un modèle `Config_Secrets.example.xlsx` est fourni). En production, ces secrets passent dans des Assets Orchestrator de type Credential (activité Get Credential).

## 9. Déploiement

Package publié sur l'Orchestrator, robot unattended, déclencheur planifié (par exemple chaque jour à 6 h) ou déclencheur sur l'arrivée d'un fichier. En production, le rangement utilise Move File au lieu de Copy File pour vider le dossier d'entrée. Pour de gros volumes : modèle dispatcher / performer avec une Queue Orchestrator (REFramework).

## 10. Plan de test

| Cas | Fichier | Résultat attendu | Résultat obtenu |
| --- | --- | --- | --- |
| Nominal | facture_01 à 03 | OK | OK |
| Commande manquante | facture_04 | EXCEPTION | EXCEPTION |
| Seuil dépassé | facture_05 | VALIDATION HUMAINE | VALIDATION HUMAINE |
| Fournisseur inconnu | facture_06 | EXCEPTION | EXCEPTION |
| Montants incohérents | facture_07 | EXCEPTION | EXCEPTION |
| Scan sans clé OCR | facture_08 | EXCEPTION « OCR non configuré » | EXCEPTION « OCR non configuré » |
| Scan avec clé OCR | facture_08 | OK via OCR | à tester avec une clé Document OCR |
| Fichier corrompu | facture_99 (faux PDF) | ERREUR SYSTEME, le lot continue | ERREUR SYSTEME après 3 tentatives, 8 autres factures traitées |
