SELECT r.run_id, r.character_class, r.race, c.engine_turn, c.loaded,
       r.core_commit, r.engine_commit, c.saved_rng_policy, c.replay_status,
       cfg.download_url AS settings_archive, cfg.member AS settings_member,
       c.save_sha256, c.original_source_url, c.save_url AS retained_url,
       c.save_member, c.verification_ref
FROM checkpoint c JOIN run r USING (run_id)
LEFT JOIN run_sources cfg ON cfg.run_id = r.run_id AND cfg.role = 'settings'
ORDER BY r.run_id;
