-- Run in Supabase SQL Editor to speed up semantic vault / RAG search.
-- Fixes match_documents timeouts reported in health audit.

-- 1) Ensure pgvector extension
create extension if not exists vector;

-- 2) Index on documents.embedding (cosine distance)
-- Adjust lists for IVFFlat after you have enough rows (rule of thumb: sqrt(row_count))
drop index if exists documents_embedding_ivfflat_idx;
create index documents_embedding_ivfflat_idx
  on documents
  using ivfflat (embedding vector_cosine_ops)
  with (lists = 100);

-- 3) Optional: raise timeout for match function only (if you wrap RPC in a function)
-- alter database postgres set statement_timeout = '30s';

-- 4) Analyze for planner
analyze documents;

-- 5) Enforce per-user authorization for private AI history.
alter table public.ai_logs enable row level security;

revoke all on table public.ai_logs from anon;
revoke all on table public.ai_logs from authenticated;
grant select, insert, delete on table public.ai_logs to authenticated;

do $$
declare
  existing_policy record;
begin
  for existing_policy in
    select policyname
    from pg_policies
    where schemaname = 'public' and tablename = 'ai_logs'
  loop
    execute format(
      'drop policy if exists %I on public.ai_logs',
      existing_policy.policyname
    );
  end loop;
end
$$;

create policy ai_logs_select_own
  on public.ai_logs
  for select
  to authenticated
  using ((select auth.uid())::text = user_id::text);

create policy ai_logs_insert_own
  on public.ai_logs
  for insert
  to authenticated
  with check ((select auth.uid())::text = user_id::text);

create policy ai_logs_delete_own
  on public.ai_logs
  for delete
  to authenticated
  using ((select auth.uid())::text = user_id::text);
