WITH identical AS (
    SELECT s.run_id AS ship, off.run_id AS control
    FROM ordinary_start roster JOIN zoo917_run s USING (run_id)
    JOIN zoo917_run off ON off.start_id = s.start_id AND s.horde_wait = 1 AND off.horde_wait = 0
        AND off.binary_sha256 = s.binary_sha256
    JOIN run_sources a ON a.run_id = s.run_id AND a.role IN ('keys', 'state', 'messages', 'trace')
    JOIN run_sources b ON b.run_id = off.run_id AND b.role = a.role AND b.sha256 = a.sha256
    GROUP BY s.run_id, off.run_id HAVING count(*) = 4
)
SELECT f.fight_id AS ship_fight, c.fight_id AS control_fight, c.participants,
       c.outcome AS control_outcome, c.outcome_turn, e.text AS control_kill,
       e.original_url, e.download_url, e.member, e.source_line
FROM identical p JOIN fight f ON f.run_id = p.ship
JOIN fight c ON c.run_id = p.control AND c.level_visit = f.level_visit
     AND c.first_frame = f.first_frame AND c.start_message_line IS f.start_message_line
     AND c.outcome_turn = f.outcome_turn AND c.participants IS f.participants
JOIN event_sources e ON e.fight_id = c.fight_id AND e.engine_turn = c.outcome_turn
     AND e.kind = 'kill' AND e.assertion = 'engine'
WHERE f.fight_id = :fight AND f.outcome = 'won' AND c.outcome = 'won';
