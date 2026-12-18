-- Відкат 14: прибирає лише нову таблицю журналу виконання сезону (без впливу на intake_operation_facts і plan_*).
drop table if exists public.plan_execution_log;
drop function if exists public.plan_execution_log_touch();
