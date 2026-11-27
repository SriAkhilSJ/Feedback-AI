import React, { createContext, useContext, useState, useEffect } from 'react';
import { workspaceApi } from '../services/api';
import { supabase, isSupabaseConfigured } from '../services/supabaseClient';

const WorkspaceContext = createContext({});

const INITIAL_WORKSPACES = [
  {
    id: 'ws-enterprise-01',
    name: 'Lunetron Enterprise Workspace',
    slug: 'lunetron-enterprise',
    description: 'Corporate customer feedback & product telemetry',
    role: 'owner',
    membersCount: 4
  },
  {
    id: 'ws-campus-02',
    name: 'ABC University Campus Life',
    slug: 'abc-university-campus',
    description: 'Student academic, hostel, and canteen feedback',
    role: 'admin',
    membersCount: 8
  },
  {
    id: 'ws-saas-03',
    name: 'CloudCore SaaS Platform',
    slug: 'cloudcore-saas',
    description: 'User onboarding & software performance complaints',
    role: 'analyst',
    membersCount: 3
  }
];

const INITIAL_MEMBERS = [
  { id: 'm-1', email: 'director@lunetron.com', fullName: 'Dr. Robert Vance', role: 'owner', joinedAt: '2024-08-15' },
  { id: 'm-2', email: 'analyst@lunetron.com', fullName: 'Lunetron Analyst (You)', role: 'admin', joinedAt: '2024-09-01' },
  { id: 'm-3', email: 'data.science@lunetron.com', fullName: 'Priya Sharma', role: 'analyst', joinedAt: '2024-10-10' },
  { id: 'm-4', email: 'observer@client.com', fullName: 'Audit Viewer', role: 'viewer', joinedAt: '2024-11-01' },
];

export const WorkspaceProvider = ({ children }) => {
  const [workspaces, setWorkspaces] = useState(INITIAL_WORKSPACES);
  const [currentWorkspace, setCurrentWorkspace] = useState(INITIAL_WORKSPACES[0]);
  const [members, setMembers] = useState(INITIAL_MEMBERS);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    const savedWsId = localStorage.getItem('active_workspace_id');
    if (savedWsId) {
      const match = workspaces.find((w) => w.id === savedWsId);
      if (match) setCurrentWorkspace(match);
    }
  }, [workspaces]);

  const selectWorkspace = (ws) => {
    setCurrentWorkspace(ws);
    localStorage.setItem('active_workspace_id', ws.id);
  };

  const createWorkspace = async (name, description) => {
    const newWs = {
      id: `ws-${Date.now()}`,
      name,
      slug: name.toLowerCase().replace(/[^a-z0-9]+/g, '-'),
      description: description || 'New organizational feedback workspace',
      role: 'owner',
      membersCount: 1
    };

    // Attempt to persist to Supabase if configured
    if (isSupabaseConfigured) {
      try {
        await supabase.from('workspaces').insert([
          { name: newWs.name, slug: newWs.slug, description: newWs.description }
        ]);
      } catch (err) {
        console.warn('Supabase workspace persistence note:', err);
      }
    }

    setWorkspaces((prev) => [newWs, ...prev]);
    selectWorkspace(newWs);
    return newWs;
  };

  const addMember = (email, role = 'analyst', fullName = '') => {
    const newMember = {
      id: `m-${Date.now()}`,
      email,
      fullName: fullName || email.split('@')[0],
      role,
      joinedAt: new Date().toISOString().split('T')[0]
    };
    setMembers((prev) => [...prev, newMember]);
    return newMember;
  };

  const updateMemberRole = (memberId, newRole) => {
    setMembers((prev) =>
      prev.map((m) => (m.id === memberId ? { ...m, role: newRole } : m))
    );
  };

  const removeMember = (memberId) => {
    setMembers((prev) => prev.filter((m) => m.id !== memberId));
  };

  return (
    <WorkspaceContext.Provider
      value={{
        workspaces,
        currentWorkspace,
        selectWorkspace,
        createWorkspace,
        members,
        addMember,
        updateMemberRole,
        removeMember,
        loading
      }}
    >
      {children}
    </WorkspaceContext.Provider>
  );
};

export const useWorkspace = () => useContext(WorkspaceContext);
