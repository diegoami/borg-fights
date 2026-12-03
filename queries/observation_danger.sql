WITH samples AS (
    SELECT r.character_class, f.depth, t.before_outcome,
           json_extract(o.prediction, '$.model') AS model,
           json_extract(o.prediction, '$.horizon_unit') AS horizon_unit,
           json_extract(o.prediction, '$.horizon') AS horizon,
           json_extract(o.prediction, '$.predicted_hp_loss') AS predicted_hp,
           o.hp_window,
           json_extract(o.hp_window, '$.complete') AS complete,
           json_extract(o.hp_window, '$.hp_before') - json_extract(o.hp_window, '$.hp_after') AS net_hp_lost,
           json_extract(o.hp_window, '$.hp_lost') AS gross_hp_lost,
           json_extract(o.hp_window, '$.hp_gained') AS gross_hp_gained,
           json_extract(o.hp_window, '$.end_turn') - json_extract(o.hp_window, '$.start_turn') AS window_ticks
    FROM fight f JOIN run r USING (run_id)
    JOIN fight_decision_timing t USING (fight_id)
    LEFT JOIN fight_observation o USING (fight_id, think)
    WHERE t.before_outcome IS NOT 0
      AND (:case IS NULL OR f.reference_case = :case) AND (:fight IS NULL OR f.fight_id = :fight)
), aligned AS (
    SELECT *, before_outcome AND complete AND horizon_unit = 'engine_ticks'
              AND horizon = window_ticks AND predicted_hp IS NOT NULL
              AND gross_hp_lost IS NOT NULL AS comparable
    FROM samples
)
SELECT character_class, depth, model, horizon_unit, horizon, count(*) AS thinks,
       count(*) FILTER (WHERE before_outcome IS NULL) AS terminal_order_unknown,
       count(*) FILTER (WHERE model IS NULL) AS missing_prediction,
       count(*) FILTER (WHERE model IS NOT NULL AND predicted_hp IS NULL) AS prediction_without_hp,
       count(predicted_hp) FILTER (WHERE before_outcome) AS hp_prediction_samples,
       avg(predicted_hp) FILTER (WHERE before_outcome) AS mean_predicted_hp,
       count(*) FILTER (WHERE hp_window IS NULL) AS missing_hp_window,
       count(*) FILTER (WHERE complete = 0) AS censored_hp_window,
       count(net_hp_lost) FILTER (WHERE before_outcome AND complete) AS complete_net_samples,
       avg(net_hp_lost) FILTER (WHERE before_outcome AND complete) AS mean_net_hp_lost,
       count(gross_hp_lost) FILTER (WHERE before_outcome AND complete) AS gross_loss_samples,
       avg(gross_hp_lost) FILTER (WHERE before_outcome AND complete) AS mean_gross_hp_lost,
       count(gross_hp_gained) FILTER (WHERE before_outcome AND complete) AS gross_gain_samples,
       avg(gross_hp_gained) FILTER (WHERE before_outcome AND complete) AS mean_gross_hp_gained,
       count(*) FILTER (WHERE comparable) AS comparable_thinks,
       avg(predicted_hp) FILTER (WHERE comparable) AS mean_comparable_predicted_hp,
       avg(gross_hp_lost) FILTER (WHERE comparable) AS mean_comparable_observed_hp_lost,
       avg(abs(predicted_hp - gross_hp_lost)) FILTER (WHERE comparable) AS mean_absolute_hp_error
FROM aligned
GROUP BY character_class, depth, model, horizon_unit, horizon
ORDER BY character_class, depth, model, horizon_unit, horizon;
