-- Staged: apply to an isolated PostgreSQL database before production approval.
-- No operational records or preliminary headcounts are inserted.
begin;
create table if not exists public.headcount_configuracoes (
 id bigserial primary key,
 equipe text not null check(length(trim(equipe)) > 0),
 inicio date not null,
 fim date,
 headcount integer not null check(headcount >= 0),
 validado boolean not null default false,
 autor text not null check(length(trim(autor)) > 0),
 motivo text not null check(length(trim(motivo)) > 0),
 criado_em timestamptz not null default now(),
 check(fim is null or fim > inicio),
 unique(equipe,inicio)
);
alter table public.headcount_configuracoes enable row level security;
revoke all on public.headcount_configuracoes from anon, authenticated;
commit;
-- Overlapping approved periods are refused by the application reader.
-- Database-level overlap exclusion still requires isolated SQL validation.
