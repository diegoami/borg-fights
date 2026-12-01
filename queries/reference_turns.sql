SELECT f.reference_case, r.arm, f.outcome, d.engine_turn, d.think,
       d.root_check, d.inner_branch, d.attack_winner, d.queued_keys,
       d.executed_action, d.resource_change, d.reply, d.download_url,
       d.member, d.source_line
FROM fight f JOIN run r USING (run_id) JOIN decision_sources d USING (fight_id)
WHERE f.reference_case = :case
ORDER BY r.arm, d.think;
