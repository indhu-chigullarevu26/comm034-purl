WITH counts AS (
    SELECT count(*) files, coalesce(sum(words),0) tokens,
           coalesce(sum(sentences),0) sentences,
           coalesce(sum(numbered),0) row_count,
           count(*) FILTER (WHERE flags > 0) review,
           round(1.0 * sum(words) / nullif(sum(sentences),0),2) average
    FROM pattern
), long_steps AS (
    SELECT coalesce(sum(n),0) extended FROM distribution WHERE length >= 16
), totals AS (
    SELECT term, sum(uses) frequency, count(*) patterns
    FROM vocabulary WHERE type = 'starts'
    GROUP BY term ORDER BY frequency DESC, term LIMIT 6
)
SELECT counts.*, extended,
       (SELECT json_group_array(json_object(
         'term',term,'frequency',frequency,'patterns',patterns)) FROM totals) starters
FROM counts CROSS JOIN long_steps;
