# UiPath Agentic Invoice Automation

Robot UiPath qui traite automatiquement des factures fournisseurs en PDF : lecture (texte natif ou OCR), extraction des champs, contrôles métier, rangement, suivi Excel et rapport par mail. Les cas à risque sont confiés à un humain (*human-in-the-loop*), et une couche IA (Document Understanding / LLM) vient compléter l'extraction.

> « Agents think, Robots do, People lead »

## Le problème métier

Un comptable reçoit chaque jour des factures PDF. Pour chacune, il recopie le fournisseur, le numéro, la date, le numéro de commande et les montants dans un fichier de suivi, vérifie que tout est cohérent, puis classe la facture ou la met de côté. C'est répétitif, fondé sur des règles, à fort volume et source d'erreurs de saisie : un bon candidat à l'automatisation.

## Ce que fait le robot

1. Parcourt le dossier `Data/Factures_Entrantes`.
2. Lit le texte de chaque PDF, ou passe par l'OCR si c'est un scan.
3. Extrait 7 champs : fournisseur, n° facture, date, n° commande, total HT, TVA, total TTC.
4. Applique les règles métier, dans cet ordre (la première vraie l'emporte) :

| Ordre | Règle | Statut |
| --- | --- | --- |
| 1 | Fournisseur absent du référentiel ou inactif | EXCEPTION |
| 2 | N° de commande absent | EXCEPTION |
| 3 | HT + TVA ≠ TTC (tolérance 0,01 €) | EXCEPTION |
| 4 | TTC > 10 000 € | VALIDATION HUMAINE |
| – | Sinon | OK |

5. Écrit une ligne par facture dans `Data/Sortie/Suivi_Factures.xlsx`.
6. Range chaque PDF dans `Traitees`, `A_Valider` ou `Exceptions`.
7. Envoie un rapport récapitulatif par mail.

## Jeu de test

`Data/Factures_Entrantes` contient 8 factures **fictives**, chacune couvrant un cas différent (deux mises en page, une facture scannée). Le corrigé est dans `Data/Resultats_Attendus.xlsx`.

| Facture | Cas | Statut attendu |
| --- | --- | --- |
| facture_01 | Atlas Fournitures, correcte | OK |
| facture_02 | Medina Tech, correcte | OK |
| facture_03 | Sahel Logistique, autre mise en page | OK |
| facture_04 | Kairouan Print, sans n° de commande | EXCEPTION |
| facture_05 | Medina Tech, 12 576,00 € TTC | VALIDATION HUMAINE |
| facture_06 | Nova Distribution, fournisseur inconnu | EXCEPTION |
| facture_07 | Atlas Fournitures, TTC incohérent | EXCEPTION |
| facture_08 | Carthage Office, scannée | OK (via OCR) |

Le jeu peut être régénéré avec `python tools/generate_test_data.py Data` (reportlab, openpyxl, pillow, pdftoppm).

## Stack

UiPath Studio 2025.10 (projet Process, expressions C#, compatibilité Windows), UiPath.PDF (lecture et OCR), Excel, Mail, Orchestrator (Assets, Jobs), Document Understanding et LLM via HTTP Request pour la partie IA.

## Avancement

Le projet est construit étape par étape, une pull request par étape :

- [x] 1. Initialisation : projet Studio, jeu de test, README
- [x] 2. Boucle sur les factures du dossier
- [x] 3. Extraction des champs (Read PDF Text + regex)
- [x] 4. Référentiel fournisseurs et règles métier
- [x] 5. Suivi Excel, rangement des fichiers, rapport mail
- [x] 6. Gestion des erreurs, configuration externalisée, workflows modulaires
- [x] 7. OCR des factures scannées (UiPath Document OCR)
- [ ] 7b. Double extraction par LLM (agent de contrôle)
- [x] 8. Documentation PDD / SDD (`docs/PDD.md`, `docs/SDD.md`)

## Architecture

| Fichier | Rôle |
| --- | --- |
| `Main.xaml` | Orchestration : configuration, référentiel, boucle sur les factures, suivi, rapport |
| `Workflows/ExtraireDonneesFacture.xaml` | Extraction des 7 champs depuis le texte (regex), exception métier si un montant manque |
| `Workflows/AppliquerReglesMetier.xaml` | Contrôles métier et décision du statut |
| `Data/Config.xlsx` | Paramètres : dossiers, fichiers, seuil de validation, tolérance |

### Gestion des erreurs

| Type | Exemple | Traitement |
| --- | --- | --- |
| Exception métier (`BusinessRuleException`) | Montant introuvable | Pas de relance, statut EXCEPTION, dossier Exceptions |
| Erreur système | PDF corrompu, fichier verrouillé | Lecture relancée 3 fois (Retry Scope), puis statut ERREUR SYSTEME ; le lot continue |
| Erreur fatale | `Config.xlsx` introuvable | Log Fatal et arrêt contrôlé |

Chaque facture est isolée dans un Try Catch : une facture en erreur n'arrête jamais le traitement des autres. Testé avec un faux PDF (`facture_99.pdf`) : classé en ERREUR SYSTEME après 3 tentatives, les 8 autres factures sont traitées normalement.

Les seuils sont des paramètres métier : passer `SeuilValidation` à 500 dans `Config.xlsx` envoie les factures de plus de 500 € en validation humaine, sans toucher au code.

## Exécuter le projet

1. Ouvrir `project.json` avec UiPath Studio 2025.10 ou plus récent.
2. Lancer `Main.xaml` (Exécuter le fichier).
3. Résultats : `Data/Sortie/Suivi_Factures.xlsx` et les PDF rangés dans `Data/Sortie/Traitees`, `A_Valider`, `Exceptions`.

Résultat sur le jeu de test (avant l'ajout de l'OCR) : 3 OK, 1 en validation humaine, 4 en exception.

### OCR des factures scannées

Quand un PDF ne contient pas de texte (facture scannée), le robot le lit avec **Read PDF With OCR** et le moteur **UiPath Document OCR**. Le texte obtenu passe ensuite dans les mêmes workflows d'extraction et de contrôle que les PDF natifs. La colonne `Source` du suivi indique `Texte natif` ou `OCR`.

Les règles métier servent de garde-fou à l'IA : si l'OCR lit mal un chiffre, le contrôle HT + TVA = TTC classe la facture en exception au lieu de la valider à tort.

Document OCR demande une clé API (gratuite avec un compte UiPath Community, dans Automation Cloud → Admin → Licences). Elle se met dans `Config_Secrets.xlsx`, ligne `DocumentOcrApiKey`. Sans clé, la facture scannée est classée en exception « Scan : OCR non configuré, vérification manuelle ».

### Rapport par mail (optionnel)

Le robot envoie le rapport par SMTP seulement si `Config_Secrets.xlsx` (à la racine du projet) contient les paramètres SMTP. Ce fichier est exclu de Git (`.gitignore`) : il ne doit jamais être commité.

1. Copier `Config_Secrets.example.xlsx` en `Config_Secrets.xlsx`.
2. Remplir la feuille `Secrets` (serveur, port, adresse, mot de passe d'application, destinataire). Avec Gmail, il faut un mot de passe d'application (validation en deux étapes activée).

Sans ce fichier, le robot fonctionne normalement et écrit simplement dans le log que le mail n'a pas été envoyé. En production, ces identifiants iraient dans un Asset Orchestrator de type Credential.
