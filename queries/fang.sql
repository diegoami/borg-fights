WITH item_cost AS (
    SELECT d.fight_id, j.key AS item, sum(j.value) AS units
    FROM decision d JOIN fight f USING (fight_id), json_each(d.resource_change) j
    WHERE f.reference_case = 'fang'
    GROUP BY d.fight_id, j.key
),
terminal AS (
    SELECT e.fight_id, e.original_url, e.download_url, e.member, e.source_line
    FROM event_sources e JOIN fight f USING (fight_id)
    WHERE f.reference_case = 'fang' AND e.engine_turn = f.outcome_turn
      AND e.kind = CASE f.outcome WHEN 'won' THEN 'kill' ELSE 'escape' END
)
SELECT r.arm, f.first_engine_turn AS contact, first.executed_action AS first_action,
       coalesce((SELECT json_group_object(item, units) FROM item_cost WHERE fight_id = f.fight_id), '{}') AS observed_cost,
       f.outcome, f.outcome_turn, f.escape_method,
       (SELECT engine_turn FROM event e WHERE e.fight_id = f.fight_id
        AND e.kind = 'escape' AND e.engine_turn > f.outcome_turn) AS later_recall_arrival,
       first.download_url AS decision_artifact, first.member AS decision_member, first.source_line AS decision_line,
       t.download_url AS outcome_artifact, t.member AS outcome_member, t.source_line AS outcome_line,
       t.original_url AS original_zoo_artifact
FROM fight f JOIN run r USING (run_id)
JOIN decision_sources first ON first.fight_id = f.fight_id AND first.think = f.first_think
JOIN terminal t USING (fight_id)
WHERE f.reference_case = 'fang'
ORDER BY r.arm DESC;
