# PDD – Traitement des factures fournisseurs

*Process Definition Document, version 1.0. Processus et chiffres fictifs, utilisés pour un projet de démonstration.*

## 1. Informations générales

| | |
| --- | --- |
| Processus | Traitement des factures fournisseurs entrantes |
| Département | Comptabilité fournisseurs |
| Propriétaire métier | Responsable comptabilité (fictif) |
| Fréquence | Quotidienne |
| Type d'automatisation cible | Robot unattended, déclenché chaque matin |

## 2. Processus actuel (AS-IS)

```mermaid
flowchart TD
    A[Le comptable ouvre le dossier des factures reçues] --> B[Il ouvre chaque PDF et relève 7 champs]
    B --> C{Fournisseur dans la liste des fournisseurs actifs ?}
    C -- non --> X[Mise de côté pour enquête]
    C -- oui --> D{N° de commande présent et montants cohérents ?}
    D -- non --> X
    D -- oui --> E{TTC > 10 000 € ?}
    E -- oui --> V[Transmission au responsable pour validation]
    E -- non --> F[Saisie dans le fichier de suivi et classement]
    V --> F
```

1. Le comptable ouvre le dossier partagé des factures reçues.
2. Il ouvre chaque PDF et relève : fournisseur, n° facture, date, n° commande, total HT, TVA, total TTC.
3. Il vérifie que le fournisseur figure dans la liste des fournisseurs actifs.
4. Il vérifie la présence du n° de commande et la cohérence des montants.
5. Il transmet au responsable les factures de plus de 10 000 € TTC.
6. Il saisit la facture dans le fichier de suivi et la classe, ou la met de côté en cas d'anomalie.

## 3. Applications utilisées

Explorateur de fichiers (dossier partagé), lecteur PDF, Excel (référentiel fournisseurs et fichier de suivi), messagerie.

## 4. Volumétrie et temps (hypothèses d'exemple)

| Indicateur | Valeur d'hypothèse |
| --- | --- |
| Factures par mois | 400 |
| Temps de traitement manuel par facture | 4 minutes |
| Temps de saisie mensuel | environ 27 heures |
| Part de factures scannées | environ 10 % |

Ces chiffres sont des hypothèses : dans un vrai projet, ils sont mesurés ou estimés avec le métier.

## 5. Règles métier

Appliquées dans cet ordre, la première règle vraie l'emporte :

| Ordre | Règle | Résultat | Pourquoi cet ordre |
| --- | --- | --- | --- |
| 1 | Fournisseur absent du référentiel ou inactif | Exception | On ne fait jamais valider un paiement à un fournisseur non référencé |
| 2 | N° de commande absent | Exception | Pas de rapprochement possible avec une commande |
| 3 | HT + TVA ≠ TTC (tolérance 0,01 €) | Exception | Erreur de calcul ou de lecture |
| 4 | TTC > 10 000 € | Validation humaine | Montant à risque |
| – | Sinon | Traitée automatiquement | |

## 6. Exceptions métier connues

| Exception | Action attendue |
| --- | --- |
| Fournisseur inconnu ou inactif | Contrôle par le comptable |
| N° de commande absent | Relance du fournisseur |
| Montants incohérents | Vérification manuelle |
| Montant supérieur à 10 000 € | Validation par le responsable |
| Document illisible | Vérification manuelle |

## 7. Périmètre cible (TO-BE)

- **Automatisé** : lecture (y compris OCR des scans), extraction, contrôles, saisie dans le suivi, classement, rapport par mail.
- **Reste humain** : traitement des exceptions, validation des montants élevés.
- **Hors périmètre** : paiement et saisie dans l'ERP (évolution possible).

## 8. Bénéfices attendus

Gain mensuel = volume × temps unitaire × taux d'automatisation.

Sur le jeu de test, le taux d'automatisation est de 4 factures sur 8 (50 %) une fois l'OCR configuré ; avec les hypothèses du point 4, cela libérerait environ 13 heures de saisie par mois. S'y ajoutent la suppression des erreurs de recopie, la traçabilité complète de chaque facture et la possibilité de traiter le flux la nuit.
