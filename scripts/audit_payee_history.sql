-- Both histories stop at the beginning of the test month.
WITH prior AS (
    SELECT sacct, racct, count(*) AS n, max(es) AS last_es
    FROM src.pay
    WHERE label = '' AND es < $cut
    GROUP BY sacct, racct
),
profiles AS (
    SELECT sacct, count(*) AS choices,
           arg_max(racct, struct_pack(n := n, t := last_es, r := racct)) AS modal,
           arg_max(racct, struct_pack(t := last_es, r := racct)) AS recent
    FROM prior
    GROUP BY sacct
),
bank_counts AS (
    SELECT ob, racct, count(*) AS n, max(es) AS last_es
    FROM src.pay
    WHERE label = '' AND es < $cut
    GROUP BY ob, racct
),
bank AS (
    SELECT ob, arg_max(racct, struct_pack(n := n, t := last_es, r := racct)) AS modal
    FROM bank_counts
    GROUP BY ob
)
SELECT count(*) AS test,
       count_if(profiles.sacct IS NOT NULL) AS known,
       count_if(prior.sacct IS NOT NULL) AS known_edge,
       count_if(profiles.modal = p.racct) AS top1,
       count_if(profiles.recent = p.racct) AS recent,
       count_if(bank.modal = p.racct AND profiles.sacct IS NOT NULL) AS bank1,
       count_if(choices = 1) AS single_payee_rows,
       count_if(choices = 1 AND profiles.modal = p.racct) AS single_hit
FROM src.pay p
LEFT JOIN profiles USING (sacct)
LEFT JOIN prior USING (sacct, racct)
LEFT JOIN bank USING (ob)
WHERE p.es >= $cut AND p.es < $end AND p.label = '';
