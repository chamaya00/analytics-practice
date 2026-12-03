{#
  matches_expected: the kata check.

  Passes when the model and the answer file hold exactly the same rows over
  the listed columns, compared as text. Fails with one row per difference:
  `missing` rows are in the answer but not in your model, `unexpected` rows
  are in your model but not in the answer. Read the first few of each: the
  pattern usually names the bug (every row of one city missing, one day
  off, duplicates).
#}
{% test matches_expected(model, expected, columns) %}

with actual as (
    select {% for c in columns %}cast({{ c }} as varchar) as {{ c }}{% if not loop.last %}, {% endif %}{% endfor %}
    from {{ model }}
),

answer as (
    select {% for c in columns %}cast({{ c }} as varchar) as {{ c }}{% if not loop.last %}, {% endif %}{% endfor %}
    from {{ expected }}
),

missing as (
    select 'missing' as diff, * from (select * from answer except all select * from actual)
),

unexpected as (
    select 'unexpected' as diff, * from (select * from actual except all select * from answer)
)

select * from missing
union all
select * from unexpected

{% endtest %}
