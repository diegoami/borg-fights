WITH pair AS (
    SELECT f.*, r.arm, r.terminal_outcome, r.terminal_turn,
           d.executed_action AS first_action, d.queued_keys, d.download_url AS decision_archive,
           d.member AS decision_member, d.source_line AS decision_line,
           e.download_url AS outcome_archive, e.member AS outcome_member, e.source_line AS outcome_line
    FROM fight f JOIN run r USING (run_id)
    JOIN decision_sources d ON d.fight_id = f.fight_id AND d.think = f.first_think
    JOIN event_sources e ON e.fight_id = f.fight_id AND e.engine_turn = f.outcome_turn
        AND e.assertion = 'engine' AND e.kind = CASE f.outcome WHEN 'won' THEN 'kill' WHEN 'escaped' THEN 'escape' END
    WHERE f.reference_case = 'fang' AND f.boundary = 'reviewed'
          AND r.core_commit = '69f1288393571305be3bc66529956a30463ca151' AND r.seed = 515721089
          AND r.source_receipt = 'pilot-cells' AND r.trace_complete = 1
)
SELECT c.first_engine_turn AS verified_common_contact_turn,
       CASE WHEN c.queued_keys <> t.queued_keys THEN c.first_engine_turn END AS first_divergence_turn,
       c.first_action AS control_first_action, t.first_action AS enabled_first_action,
       c.outcome AS control_fight_outcome, c.escape_method AS control_escape_method,
       c.outcome_turn AS control_escape_turn, c.terminal_outcome AS control_run_outcome,
       c.terminal_turn AS control_run_end_turn,
       CASE WHEN c.outcome = 'escaped' THEN 0 END AS observed_control_combat_win,
       CASE WHEN c.queued_keys <> t.queued_keys AND c.outcome = 'escaped' THEN 1 END AS matched_combat_censored,
       t.outcome AS enabled_fight_outcome, t.outcome_turn AS enabled_fight_end_turn,
       c.decision_archive AS control_decision_archive, c.decision_member AS control_decision_member,
       c.decision_line AS control_decision_line, c.outcome_archive AS control_outcome_archive,
       c.outcome_member AS control_outcome_member, c.outcome_line AS control_outcome_line,
       t.decision_archive AS enabled_decision_archive, t.decision_member AS enabled_decision_member,
       t.decision_line AS enabled_decision_line, t.outcome_archive AS enabled_outcome_archive,
       t.outcome_member AS enabled_outcome_member, t.outcome_line AS enabled_outcome_line
FROM pair c JOIN pair t ON c.arm = 'ship' AND t.arm = 'hopeless'
WHERE c.first_engine_turn = t.first_engine_turn AND c.first_frame = t.first_frame;
