create table projects (
  id uuid primary key default gen_random_uuid(),
  name text not null check (char_length(name) > 0),
  owner_id uuid references auth.users(id) on delete cascade not null default auth.uid(),
  created_at timestamptz default now()
);

create table tasks (
  id uuid primary key default gen_random_uuid(),
  project_id uuid references projects(id) on delete cascade not null,
  title text not null check (char_length(title) > 0),
  status text not null default 'todo' check (status in ('todo', 'in_progress', 'done')),
  created_at timestamptz default now()
);

alter table projects enable row level security;
alter table tasks enable row level security;

create policy "Users manage own projects"
on projects for all
using (auth.uid() = owner_id)
with check (auth.uid() = owner_id);

create policy "Users manage tasks of own projects"
on tasks for all
using (exists (select 1 from projects p where p.id = tasks.project_id and p.owner_id = auth.uid()))
with check (exists (select 1 from projects p where p.id = tasks.project_id and p.owner_id = auth.uid()));


grant usage on schema public to authenticated;
grant select, insert, update, delete on public.projects to authenticated;
grant select, insert, update, delete on public.tasks to authenticated;