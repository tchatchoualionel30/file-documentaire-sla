# Règles de la file

## Sources synthétiques

La graine 42 fige 30 jours de novembre 2026. Les horodatages locaux ont une précision à la seconde. La période ne comprend pas de changement d’heure.

| Fichier | Grain | Colonnes et unités |
|---|---|---|
| documents.csv | doc_id | Type, canal, réception, clé fournisseur fictive, montant HT en euros |
| evenements.csv | occurrence reçue | event_id, doc_id, code de statut, heure métier et heure d’ingestion |
| regles.csv | type | délai en heures calendaires et champ indispensable |
| affectations.csv | doc_id | équipe fictive responsable |

## Traitement

Le chargement Python vérifie les clés des tables de référence. Deux contenus distincts pour le même identifiant d’événement sont tous deux isolés. Un rejeu identique est tracé puis ignoré. Une pièce orpheline, un statut inconnu ou une date incohérente ne change jamais le dernier état. Sur 875 lignes, 870 sont admises, une est répétée, deux sont en collision, une est orpheline et une comporte une date impossible.

La requête SQLite retient les documents déjà reçus et ordonne les événements par horodatage métier décroissant, puis par identifiant décroissant pour trancher une égalité. NEW indique la réception, CTRL le contrôle, WAIT une attente, FIN ou CLOS la fin. Il s’agit d’une reconstruction de la réalité métier, susceptible d'intégrer un événement tardif, et non d'un instantané de ce qui était connu lors d'une publication antérieure.

Une pièce sans état final ou incomplète reste ouverte. Le retard commence strictement après la réception plus 24 h pour une facture, 36 h pour un avoir, 48 h pour un contrat. Le dénominateur du taux de retard est le stock ouvert. Sans ouvert, le taux est indisponible. Les durées des dossiers clos, calculées de la réception au dernier état final, donnent la médiane et le quantile 0,9 par interpolation linéaire.

La file trie d’abord les retards, puis les données manquantes et l’échéance. Les filtres de date, de canal et d'équipe portent sur les indicateurs et les actions. Le journal global couvre le fichier complet. Les exports utilisent UTF-8 avec BOM, séparateur point-virgule et décimale française. Le rejeu recalcule une base en mémoire à partir de deux lectures complètes du lot. Aucun document source n'est modifié.
