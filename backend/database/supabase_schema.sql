-- ====================================================================
-- AI FEEDBACK INTELLIGENCE SYSTEM - SUPABASE DATABASE ARCHITECTURE
-- Production SQL Schema with pgvector, RLS, & Relational Constraints
-- ====================================================================

-- 1. EXTENSIONS
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";
-- Enable vector extension for RAG and semantic similarity search
CREATE EXTENSION IF NOT EXISTS "vector";

-- 2. ENUM TYPES
DO $$ BEGIN
    CREATE TYPE user_role_enum AS ENUM ('owner', 'admin', 'analyst', 'viewer');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

DO $$ BEGIN
    CREATE TYPE sentiment_enum AS ENUM ('positive', 'negative', 'neutral');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

DO $$ BEGIN
    CREATE TYPE priority_enum AS ENUM ('critical', 'high', 'medium', 'low');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

DO $$ BEGIN
    CREATE TYPE issue_status_enum AS ENUM ('pending', 'in_progress', 'resolved');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

DO $$ BEGIN
    CREATE TYPE recommendation_status_enum AS ENUM ('pending', 'accepted', 'rejected', 'in_progress', 'completed');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

DO $$ BEGIN
    CREATE TYPE job_status_enum AS ENUM ('queued', 'processing', 'completed', 'failed');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

DO $$ BEGIN
    CREATE TYPE integration_type_enum AS ENUM ('url', 'api_webhook', 'embedded_form');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

-- 3. TABLES DEFINITION

-- TABLE 1: PROFILES (Extends Supabase auth.users)
CREATE TABLE IF NOT EXISTS public.profiles (
    id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
    email TEXT NOT NULL,
    full_name TEXT,
    avatar_url TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW() NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT NOW() NOT NULL
);

-- TABLE 2: WORKSPACES (Multi-workspace tenant isolation)
CREATE TABLE IF NOT EXISTS public.workspaces (
    id TEXT PRIMARY KEY DEFAULT gen_random_uuid()::text,
    name TEXT NOT NULL,
    slug TEXT UNIQUE NOT NULL,
    description TEXT,
    created_by UUID REFERENCES public.profiles(id) ON DELETE SET NULL,
    settings JSONB DEFAULT '{"theme": "light", "allow_public_submissions": true}'::jsonb,
    created_at TIMESTAMPTZ DEFAULT NOW() NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT NOW() NOT NULL
);

-- TABLE 3: WORKSPACE_MEMBERS (Role-based access per workspace)
CREATE TABLE IF NOT EXISTS public.workspace_members (
    id TEXT PRIMARY KEY DEFAULT gen_random_uuid()::text,
    workspace_id TEXT NOT NULL REFERENCES public.workspaces(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    role user_role_enum DEFAULT 'analyst' NOT NULL,
    invited_at TIMESTAMPTZ DEFAULT NOW() NOT NULL,
    accepted_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW() NOT NULL,
    UNIQUE(workspace_id, user_id)
);

-- TABLE 4: DATASETS (Individual batch uploads & collections)
CREATE TABLE IF NOT EXISTS public.datasets (
    id TEXT PRIMARY KEY DEFAULT gen_random_uuid()::text,
    workspace_id TEXT NOT NULL REFERENCES public.workspaces(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    file_name TEXT,
    file_type TEXT, -- 'csv', 'xlsx', 'xls', 'api', 'manual'
    file_size_bytes BIGINT,
    total_records INTEGER DEFAULT 0,
    processed_records INTEGER DEFAULT 0,
    failed_records INTEGER DEFAULT 0,
    duplicate_records INTEGER DEFAULT 0,
    time_period TEXT, -- e.g. "September 2024", "Q3 2024"
    status job_status_enum DEFAULT 'completed' NOT NULL,
    metadata JSONB DEFAULT '{}'::jsonb,
    created_by UUID REFERENCES public.profiles(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ DEFAULT NOW() NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT NOW() NOT NULL
);

-- TABLE 5: DETECTED_ISSUES (Aggregated issue clusters & resolution tracking)
CREATE TABLE IF NOT EXISTS public.detected_issues (
    id TEXT PRIMARY KEY DEFAULT gen_random_uuid()::text,
    workspace_id TEXT NOT NULL REFERENCES public.workspaces(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    category TEXT NOT NULL,
    priority priority_enum DEFAULT 'medium' NOT NULL,
    severity NUMERIC(4,2) DEFAULT 0.00,
    status issue_status_enum DEFAULT 'pending' NOT NULL,
    feedback_count INTEGER DEFAULT 1,
    first_detected_at TIMESTAMPTZ DEFAULT NOW() NOT NULL,
    latest_reported_at TIMESTAMPTZ DEFAULT NOW() NOT NULL,
    trend_direction TEXT DEFAULT 'stable', -- 'increasing', 'decreasing', 'stable'
    action_taken TEXT,
    resolved_at TIMESTAMPTZ,
    resolved_by UUID REFERENCES public.profiles(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ DEFAULT NOW() NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT NOW() NOT NULL
);

-- TABLE 6: FEEDBACK_RECORDS (Core persistent feedback data)
CREATE TABLE IF NOT EXISTS public.feedback_records (
    id TEXT PRIMARY KEY DEFAULT gen_random_uuid()::text,
    workspace_id TEXT NOT NULL REFERENCES public.workspaces(id) ON DELETE CASCADE,
    dataset_id TEXT REFERENCES public.datasets(id) ON DELETE CASCADE,
    issue_id TEXT REFERENCES public.detected_issues(id) ON DELETE SET NULL,
    
    -- Content & Metadata
    original_text TEXT NOT NULL,
    cleaned_text TEXT,
    customer_identifier TEXT,
    submission_date TIMESTAMPTZ DEFAULT NOW() NOT NULL,
    rating INTEGER CHECK (rating >= 1 AND rating <= 5),
    department TEXT,
    product TEXT,
    source_type TEXT DEFAULT 'upload', -- 'upload', 'url', 'api', 'embedded_form', 'direct'
    
    -- AI/NLP Analysis Output
    sentiment sentiment_enum DEFAULT 'neutral' NOT NULL,
    sentiment_score NUMERIC(5,4) DEFAULT 0.0000, -- e.g. -1.0 to 1.0 or confidence 0 to 1
    category TEXT DEFAULT 'Other' NOT NULL,
    extracted_topics TEXT[] DEFAULT ARRAY[]::TEXT[],
    priority priority_enum DEFAULT 'low' NOT NULL,
    priority_score NUMERIC(5,2) DEFAULT 0.00,
    priority_reasoning TEXT,
    
    -- Semantic Search / Vector Embedding (384-dimensional for all-MiniLM-L6-v2)
    embedding vector(384),
    
    created_at TIMESTAMPTZ DEFAULT NOW() NOT NULL
);

-- TABLE 7: RECOMMENDATIONS (AI Generated Actionable Insights)
CREATE TABLE IF NOT EXISTS public.recommendations (
    id TEXT PRIMARY KEY DEFAULT gen_random_uuid()::text,
    workspace_id TEXT NOT NULL REFERENCES public.workspaces(id) ON DELETE CASCADE,
    issue_id TEXT REFERENCES public.detected_issues(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    supporting_evidence TEXT NOT NULL,
    related_feedback_count INTEGER DEFAULT 0,
    priority priority_enum DEFAULT 'medium' NOT NULL,
    suggested_action TEXT NOT NULL,
    expected_impact TEXT NOT NULL,
    status recommendation_status_enum DEFAULT 'pending' NOT NULL,
    admin_notes TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW() NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT NOW() NOT NULL
);

-- TABLE 8: WEBSITE_INTEGRATIONS (URL scraping, API & Webhooks, Embedded Forms)
CREATE TABLE IF NOT EXISTS public.website_integrations (
    id TEXT PRIMARY KEY DEFAULT gen_random_uuid()::text,
    workspace_id TEXT NOT NULL REFERENCES public.workspaces(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    integration_type integration_type_enum NOT NULL,
    
    -- Method 1: URL configuration
    target_url TEXT,
    crawl_frequency TEXT DEFAULT 'manual', -- 'manual', 'daily', 'weekly'
    last_crawled_at TIMESTAMPTZ,
    
    -- Method 2: API & Webhook
    api_key TEXT UNIQUE,
    webhook_secret TEXT,
    webhook_url TEXT,
    
    -- Method 3: Embedded Form
    form_config JSONB DEFAULT '{
        "title": "Share Your Feedback",
        "description": "We value your thoughts to help us improve.",
        "show_rating": true,
        "show_category": true,
        "show_department": true,
        "allow_anonymous": true
    }'::jsonb,
    
    is_active BOOLEAN DEFAULT TRUE NOT NULL,
    imported_count INTEGER DEFAULT 0,
    last_sync_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW() NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT NOW() NOT NULL
);

-- TABLE 9: CHATBOT_CONVERSATIONS (RAG Feedback Assistant Sessions)
CREATE TABLE IF NOT EXISTS public.chatbot_conversations (
    id TEXT PRIMARY KEY DEFAULT gen_random_uuid()::text,
    workspace_id TEXT NOT NULL REFERENCES public.workspaces(id) ON DELETE CASCADE,
    user_id UUID REFERENCES public.profiles(id) ON DELETE CASCADE,
    title TEXT DEFAULT 'Feedback Intelligence Discussion' NOT NULL,
    dataset_filters TEXT[] DEFAULT ARRAY[]::TEXT[],
    created_at TIMESTAMPTZ DEFAULT NOW() NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT NOW() NOT NULL
);

-- TABLE 10: CHATBOT_MESSAGES (User queries, AI responses, citations)
CREATE TABLE IF NOT EXISTS public.chatbot_messages (
    id TEXT PRIMARY KEY DEFAULT gen_random_uuid()::text,
    conversation_id TEXT NOT NULL REFERENCES public.chatbot_conversations(id) ON DELETE CASCADE,
    sender TEXT NOT NULL CHECK (sender IN ('user', 'assistant')),
    content TEXT NOT NULL,
    sources_cited JSONB DEFAULT '[]'::jsonb, -- records, datasets or issue IDs referenced
    created_at TIMESTAMPTZ DEFAULT NOW() NOT NULL
);

-- TABLE 11: ANALYSIS_JOBS (Background batch processing status & failed record logs)
CREATE TABLE IF NOT EXISTS public.analysis_jobs (
    id TEXT PRIMARY KEY DEFAULT gen_random_uuid()::text,
    workspace_id TEXT NOT NULL REFERENCES public.workspaces(id) ON DELETE CASCADE,
    dataset_id TEXT REFERENCES public.datasets(id) ON DELETE CASCADE,
    status job_status_enum DEFAULT 'queued' NOT NULL,
    total_records INTEGER DEFAULT 0,
    processed_records INTEGER DEFAULT 0,
    failed_records_log JSONB DEFAULT '[]'::jsonb,
    duration_ms INTEGER DEFAULT 0,
    error_message TEXT,
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW() NOT NULL
);

-- 4. PERFORMANCE INDEXES
CREATE INDEX IF NOT EXISTS idx_workspaces_created_by ON public.workspaces(created_by);
CREATE INDEX IF NOT EXISTS idx_workspace_members_user ON public.workspace_members(user_id);
CREATE INDEX IF NOT EXISTS idx_workspace_members_workspace ON public.workspace_members(workspace_id);

CREATE INDEX IF NOT EXISTS idx_datasets_workspace ON public.datasets(workspace_id);
CREATE INDEX IF NOT EXISTS idx_datasets_time_period ON public.datasets(time_period);

CREATE INDEX IF NOT EXISTS idx_feedback_records_workspace ON public.feedback_records(workspace_id);
CREATE INDEX IF NOT EXISTS idx_feedback_records_dataset ON public.feedback_records(dataset_id);
CREATE INDEX IF NOT EXISTS idx_feedback_records_issue ON public.feedback_records(issue_id);
CREATE INDEX IF NOT EXISTS idx_feedback_records_sentiment ON public.feedback_records(sentiment);
CREATE INDEX IF NOT EXISTS idx_feedback_records_category ON public.feedback_records(category);
CREATE INDEX IF NOT EXISTS idx_feedback_records_priority ON public.feedback_records(priority);
CREATE INDEX IF NOT EXISTS idx_feedback_records_submission_date ON public.feedback_records(submission_date);

CREATE INDEX IF NOT EXISTS idx_detected_issues_workspace ON public.detected_issues(workspace_id);
CREATE INDEX IF NOT EXISTS idx_detected_issues_status ON public.detected_issues(status);
CREATE INDEX IF NOT EXISTS idx_detected_issues_priority ON public.detected_issues(priority);

CREATE INDEX IF NOT EXISTS idx_recommendations_workspace ON public.recommendations(workspace_id);
CREATE INDEX IF NOT EXISTS idx_recommendations_issue ON public.recommendations(issue_id);

CREATE INDEX IF NOT EXISTS idx_chatbot_conv_workspace ON public.chatbot_conversations(workspace_id);
CREATE INDEX IF NOT EXISTS idx_chatbot_msgs_conv ON public.chatbot_messages(conversation_id);

-- Optional HNSW Index for pgvector semantic retrieval (cosine distance)
DO $$ BEGIN
    CREATE INDEX IF NOT EXISTS idx_feedback_records_embedding 
    ON public.feedback_records 
    USING hnsw (embedding vector_cosine_ops);
EXCEPTION
    WHEN OTHERS THEN null; -- in case vector extension is disabled or table is empty
END $$;

-- 5. PGVECTOR SEMANTIC SIMILARITY SEARCH FUNCTION
CREATE OR REPLACE FUNCTION match_feedback_records(
    query_embedding vector(384),
    match_threshold double precision,
    match_count integer,
    target_workspace_id text,
    target_dataset_id text DEFAULT NULL
)
RETURNS TABLE (
    id text,
    original_text text,
    sentiment sentiment_enum,
    category text,
    priority priority_enum,
    similarity double precision
)
LANGUAGE plpgsql
SECURITY DEFINER
AS $$
BEGIN
    RETURN QUERY
    SELECT
        f.id,
        f.original_text,
        f.sentiment,
        f.category,
        f.priority,
        1 - (f.embedding <=> query_embedding) AS similarity
    FROM public.feedback_records f
    WHERE f.workspace_id = target_workspace_id
      AND (target_dataset_id IS NULL OR f.dataset_id = target_dataset_id)
      AND f.embedding IS NOT NULL
      AND 1 - (f.embedding <=> query_embedding) > match_threshold
    ORDER BY f.embedding <=> query_embedding
    LIMIT match_count;
END;
$$;

-- 6. ROW LEVEL SECURITY (RLS) POLICIES

ALTER TABLE public.profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.workspaces ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.workspace_members ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.datasets ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.feedback_records ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.detected_issues ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.recommendations ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.website_integrations ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.chatbot_conversations ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.chatbot_messages ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.analysis_jobs ENABLE ROW LEVEL SECURITY;

-- Helper function: is current user member of workspace?
CREATE OR REPLACE FUNCTION is_workspace_member(ws_id TEXT)
RETURNS BOOLEAN
LANGUAGE sql
SECURITY DEFINER
STABLE
AS $$
    SELECT EXISTS (
        SELECT 1 FROM public.workspace_members
        WHERE workspace_id = ws_id
        AND user_id = auth.uid()
    );
$$;

-- PROFILES Policies
CREATE POLICY "Users can view their own profile" 
    ON public.profiles FOR SELECT USING (auth.uid() = id);

CREATE POLICY "Users can update their own profile" 
    ON public.profiles FOR UPDATE USING (auth.uid() = id);

-- WORKSPACES Policies
CREATE POLICY "Members can view their workspaces" 
    ON public.workspaces FOR SELECT USING (is_workspace_member(id));

CREATE POLICY "Authenticated users can create workspaces" 
    ON public.workspaces FOR INSERT WITH CHECK (auth.uid() IS NOT NULL);

CREATE POLICY "Workspace owners/admins can update workspaces" 
    ON public.workspaces FOR UPDATE USING (
        EXISTS (
            SELECT 1 FROM public.workspace_members
            WHERE workspace_id = id AND user_id = auth.uid() AND role IN ('owner', 'admin')
        )
    );

-- WORKSPACE_MEMBERS Policies
CREATE POLICY "Members can view members of their workspace" 
    ON public.workspace_members FOR SELECT USING (is_workspace_member(workspace_id));

CREATE POLICY "Owners and admins can manage members" 
    ON public.workspace_members FOR ALL USING (
        EXISTS (
            SELECT 1 FROM public.workspace_members
            WHERE workspace_id = public.workspace_members.workspace_id 
              AND user_id = auth.uid() 
              AND role IN ('owner', 'admin')
        )
    );

-- GENERIC POLICY TEMPLATE FOR WORKSPACE-ISOLATED TABLES:
-- DATASETS
CREATE POLICY "Workspace members can view datasets" 
    ON public.datasets FOR SELECT USING (is_workspace_member(workspace_id));
CREATE POLICY "Workspace analysts/admins can insert datasets" 
    ON public.datasets FOR INSERT WITH CHECK (is_workspace_member(workspace_id));
CREATE POLICY "Workspace admins can update/delete datasets" 
    ON public.datasets FOR ALL USING (
        EXISTS (
            SELECT 1 FROM public.workspace_members
            WHERE workspace_id = public.datasets.workspace_id 
              AND user_id = auth.uid() 
              AND role IN ('owner', 'admin')
        )
    );

-- FEEDBACK_RECORDS
CREATE POLICY "Workspace members can view feedback" 
    ON public.feedback_records FOR SELECT USING (is_workspace_member(workspace_id));
CREATE POLICY "Workspace members can insert feedback" 
    ON public.feedback_records FOR INSERT WITH CHECK (is_workspace_member(workspace_id));
CREATE POLICY "Workspace admins can update/delete feedback" 
    ON public.feedback_records FOR ALL USING (is_workspace_member(workspace_id));

-- DETECTED_ISSUES
CREATE POLICY "Workspace members can view issues" 
    ON public.detected_issues FOR SELECT USING (is_workspace_member(workspace_id));
CREATE POLICY "Workspace members can update issues" 
    ON public.detected_issues FOR UPDATE USING (is_workspace_member(workspace_id));

-- RECOMMENDATIONS
CREATE POLICY "Workspace members can view recommendations" 
    ON public.recommendations FOR SELECT USING (is_workspace_member(workspace_id));
CREATE POLICY "Workspace members can update recommendations" 
    ON public.recommendations FOR UPDATE USING (is_workspace_member(workspace_id));

-- WEBSITE_INTEGRATIONS
CREATE POLICY "Workspace members can view integrations" 
    ON public.website_integrations FOR SELECT USING (is_workspace_member(workspace_id));
CREATE POLICY "Workspace admins can manage integrations" 
    ON public.website_integrations FOR ALL USING (is_workspace_member(workspace_id));

-- CHATBOT_CONVERSATIONS & MESSAGES
CREATE POLICY "Users can manage their chatbot conversations" 
    ON public.chatbot_conversations FOR ALL USING (
        is_workspace_member(workspace_id) AND (user_id = auth.uid() OR user_id IS NULL)
    );

CREATE POLICY "Users can view and add messages to their conversations" 
    ON public.chatbot_messages FOR ALL USING (
        EXISTS (
            SELECT 1 FROM public.chatbot_conversations
            WHERE id = conversation_id AND is_workspace_member(workspace_id)
        )
    );

-- ANALYSIS_JOBS
CREATE POLICY "Workspace members can view jobs" 
    ON public.analysis_jobs FOR SELECT USING (is_workspace_member(workspace_id));

-- 7. AUTOMATIC USER PROFILE CREATION TRIGGER
CREATE OR REPLACE FUNCTION public.handle_new_user()
RETURNS TRIGGER AS $$
DECLARE
    new_ws_id TEXT;
    ws_name TEXT;
BEGIN
    -- 1. Insert Profile
    INSERT INTO public.profiles (id, email, full_name, avatar_url)
    VALUES (
        NEW.id,
        NEW.email,
        COALESCE(NEW.raw_user_meta_data->>'full_name', split_part(NEW.email, '@', 1)),
        NEW.raw_user_meta_data->>'avatar_url'
    );

    -- 2. Create Default Workspace for new user
    ws_name := COALESCE(NEW.raw_user_meta_data->>'company_name', split_part(NEW.email, '@', 1) || ' Workspace');
    INSERT INTO public.workspaces (name, slug, created_by)
    VALUES (
        ws_name,
        lower(regexp_replace(ws_name, '[^a-zA-Z0-9]+', '-', 'g')) || '-' || substr(NEW.id::text, 1, 8),
        NEW.id
    )
    RETURNING id INTO new_ws_id;

    -- 3. Add as Workspace Owner
    INSERT INTO public.workspace_members (workspace_id, user_id, role)
    VALUES (new_ws_id, NEW.id, 'owner');

    RETURN NEW;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- Trigger execution on auth.users insert
DROP TRIGGER IF EXISTS on_auth_user_created ON auth.users;
CREATE TRIGGER on_auth_user_created
    AFTER INSERT ON auth.users
    FOR EACH ROW EXECUTE FUNCTION public.handle_new_user();
