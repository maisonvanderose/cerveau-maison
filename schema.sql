PRAGMA foreign_keys = ON;

CREATE TABLE accounts (
    id     INTEGER PRIMARY KEY,
    name   TEXT NOT NULL
);

CREATE TABLE organizations (
    id          INTEGER PRIMARY KEY,
    account_id  INTEGER NOT NULL REFERENCES accounts(id),
    name        TEXT NOT NULL,
    type        TEXT NOT NULL CHECK (type IN ('brand', 'agency', 'client', 'venue', 'vendor', 'platform')),
    sector      TEXT,
    notes       TEXT
);

CREATE TABLE contacts (
    id              INTEGER PRIMARY KEY,
    account_id      INTEGER NOT NULL REFERENCES accounts(id),
    organization_id INTEGER REFERENCES organizations(id),
    name            TEXT NOT NULL,
    email           TEXT,
    role            TEXT,
    how_we_met      TEXT,
    notes           TEXT
);

CREATE TABLE projects (
    id          INTEGER PRIMARY KEY,
    account_id  INTEGER NOT NULL REFERENCES accounts(id),
    name        TEXT NOT NULL,
    city        TEXT,
    country     TEXT,
    start_date  TEXT,
    end_date    TEXT,
    status      TEXT NOT NULL DEFAULT 'planned'
                CHECK (status IN ('planned', 'confirmed', 'in_progress', 'completed', 'cancelled')),
    budget      REAL
);

CREATE TABLE opportunities (
    id                  INTEGER PRIMARY KEY,
    account_id          INTEGER NOT NULL REFERENCES accounts(id),
    organization_id     INTEGER NOT NULL REFERENCES organizations(id),
    contact_id          INTEGER REFERENCES contacts(id),
    project_id          INTEGER REFERENCES projects(id),
    title               TEXT NOT NULL,
    deal_type           TEXT NOT NULL DEFAULT 'paid'
                        CHECK (deal_type IN ('paid', 'gifted', 'affiliate', 'hybrid')),
    stage               TEXT NOT NULL DEFAULT 'idea'
                        CHECK (stage IN ('idea', 'pitched', 'in_discussion', 'won', 'lost')),
    value               REAL,
    currency            TEXT NOT NULL DEFAULT 'EUR',
    next_action         TEXT,
    next_action_date    TEXT,
    lost_reason         TEXT,
    created_at          TEXT NOT NULL DEFAULT (date('now'))
);

CREATE TABLE interactions (
    id               INTEGER PRIMARY KEY,
    account_id       INTEGER NOT NULL REFERENCES accounts(id),
    contact_id       INTEGER REFERENCES contacts(id),
    organization_id  INTEGER REFERENCES organizations(id),
    opportunity_id   INTEGER REFERENCES opportunities(id),
    date             TEXT NOT NULL,
    channel          TEXT NOT NULL CHECK (channel IN
                     ('email', 'instagram_dm', 'call', 'meeting', 'event', 'whatsapp', 'other')),
    summary          TEXT NOT NULL,
    follow_up_date   TEXT
                     CHECK ((contact_id IS NOT NULL) + (organization_id IS NOT NULL) + (opportunity_id IS NOT NULL) >= 1)
);

CREATE TABLE deliverables (
    id                 INTEGER PRIMARY KEY,
    account_id         INTEGER NOT NULL REFERENCES accounts(id),
    opportunity_id     INTEGER NOT NULL REFERENCES opportunities(id),
    platform           TEXT NOT NULL,
    format             TEXT NOT NULL,
    quantity           INTEGER NOT NULL DEFAULT 1 CHECK (quantity > 0),
    due_date           TEXT,
    production_stage   TEXT NOT NULL DEFAULT 'creative'
                       CHECK (production_stage IN ('creative', 'filming', 'editing', 'revision', 'completed')),
    revisions_allowed  INTEGER,
    revisions_used     INTEGER NOT NULL DEFAULT 0,
    publish_date       TEXT,
    url                TEXT
);

CREATE TABLE talents (
    id          INTEGER PRIMARY KEY,
    account_id  INTEGER NOT NULL REFERENCES accounts(id),
    name        TEXT NOT NULL,
    discipline  TEXT,
    city        TEXT,
    languages   TEXT,
    notes       TEXT
);

CREATE TABLE talent_projects (
    talent_id   INTEGER NOT NULL REFERENCES talents(id),
    project_id  INTEGER NOT NULL REFERENCES projects(id),
    role        TEXT,
    PRIMARY KEY (talent_id, project_id)
);

CREATE TABLE project_organizations (
    project_id      INTEGER NOT NULL REFERENCES projects(id),
    organization_id INTEGER NOT NULL REFERENCES organizations(id),
    role            TEXT NOT NULL CHECK (role IN ('venue', 'end_client', 'partner')),
    PRIMARY KEY (project_id, organization_id, role)
);

CREATE TABLE social_profiles (
    id              INTEGER PRIMARY KEY,
    account_id      INTEGER NOT NULL REFERENCES accounts(id),
    organization_id INTEGER REFERENCES organizations(id),
    contact_id      INTEGER REFERENCES contacts(id),
    talent_id       INTEGER REFERENCES talents(id),
    platform        TEXT NOT NULL CHECK (platform IN
                    ('instagram', 'facebook', 'tiktok', 'youtube', 'linkedin', 'x', 'threads', 'pinterest', 'website', 'other')),
    handle          TEXT NOT NULL,
    followers       INTEGER,
    CHECK ((organization_id IS NOT NULL) + (contact_id IS NOT NULL) + (talent_id IS NOT NULL) = 1)
);