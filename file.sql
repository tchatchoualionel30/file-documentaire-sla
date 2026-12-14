-- Le paramètre :arrete donne l'heure métier de la photographie.
-- Les événements valides sont déjà dédupliqués à l'ingestion.
WITH normalises AS (
 SELECT doc_id,event_id,horodatage,
 CASE upper(trim(statut))
   WHEN 'FIN' THEN 'Traité' WHEN 'CLOS' THEN 'Traité'
   WHEN 'CTRL' THEN 'En contrôle' WHEN 'NEW' THEN 'Reçu'
   WHEN 'WAIT' THEN 'En attente' END AS etat
 FROM events WHERE horodatage <= :arrete
), versions AS (
 SELECT *,row_number() OVER (PARTITION BY doc_id ORDER BY horodatage DESC,event_id DESC) AS rang
 FROM normalises
), stock AS (
 SELECT d.*,a.equipe,r.delai_heures,coalesce(v.etat,'Reçu') AS etat,
 datetime(d.recu_le,'+'||r.delai_heures||' hours') AS echeance,
 CASE WHEN r.champ_requis='cle_fournisseur' AND trim(d.cle_fournisseur)='' THEN 'Référence manquante'
      WHEN r.champ_requis='montant_ht' AND d.montant_ht IS NULL THEN 'Montant manquant' END AS defaut,
 v.horodatage AS derniere_action
 FROM documents d JOIN regles r USING(type) JOIN affectations a USING(doc_id)
 LEFT JOIN versions v ON v.doc_id=d.doc_id AND v.rang=1
 WHERE d.recu_le<=:arrete
), statut AS (
 SELECT *, (etat!='Traité' OR defaut IS NOT NULL) AS ouvert FROM stock
)
SELECT *, ouvert AND echeance<:arrete AS hors_delai,
 round((unixepoch(CASE WHEN ouvert THEN :arrete ELSE derniere_action END)-unixepoch(recu_le))/3600.0,2) AS heures,
 CASE WHEN defaut IS NOT NULL THEN 'À corriger'
      WHEN NOT ouvert THEN 'Terminé' WHEN echeance<:arrete THEN 'Relancer'
      WHEN etat='En attente' THEN 'Demander la pièce' ELSE 'Vérifier' END AS action
FROM statut ORDER BY ouvert DESC,hors_delai DESC,defaut IS NOT NULL DESC,echeance,doc_id
