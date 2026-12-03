SELECT f.run_id, f.fight_id, f.depth, f.outcome, f.outcome_turn, d.think, d.engine_turn,
       t.before_outcome, d.trace_schema, d.root_check, d.inner_branch, d.attack_winner,
       d.queued_keys, d.executed_action AS indexed_action, d.resource_change AS indexed_cost,
       d.reply AS indexed_reply, d.evidence_ref,
       d.original_url AS decision_original_url, d.download_url AS decision_download_url,
       d.member AS decision_member, d.source_line AS decision_line,
       o.observation_schema, o.decision_id, o.checks, o.checks_complete, o.candidates,
       o.available_responses, o.availability_complete, o.prediction, o.hp_window,
       o.commands, o.monster_events, o.original_url AS observation_original_url,
       o.download_url AS observation_download_url, o.revision AS observation_revision,
       o.member AS observation_member, o.source_line AS observation_line, o.sha256 AS observation_sha256
FROM fight f JOIN decision_sources d USING (fight_id)
JOIN fight_decision_timing t USING (fight_id, think)
LEFT JOIN fight_observation_sources o USING (fight_id, think)
WHERE (:case IS NOT NULL OR :fight IS NOT NULL)
  AND (:case IS NULL OR f.reference_case = :case) AND (:fight IS NULL OR f.fight_id = :fight)
ORDER BY f.fight_id, d.think;
