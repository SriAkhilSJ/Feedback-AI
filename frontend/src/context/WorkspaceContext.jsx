import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { workspaceApi } from '../services/api';
import { useAuth } from './AuthContext';

const WorkspaceContext = createContext({});

const ACTIVE_WORKSPACE_KEY = 'active_workspace_id';

// The workspace list is the person's memberships, read from the API. There are
// no seed rows and no demo tenant: an account with no workspace sees an empty
// list, which is what makes the "create your business" step necessary.
export const WorkspaceProvider = ({ children }) => {
  const { user, loading: authLoading } = useAuth();
  const [workspaces, setWorkspaces] = useState([]);
  const [currentWorkspace, setCurrentWorkspace] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  // The id whose list has actually been read. A boolean would be true from the
  // signed-out first render, which is what bounced signed-in people to /signin.
  const [loadedFor, setLoadedFor] = useState(null);

  const refresh = useCallback(async () => {
    if (!user) {
      setWorkspaces([]);
      setCurrentWorkspace(null);
      setLoadedFor(null);
      return;
    }
    setLoadedFor(null);
    setLoading(true);
    setError(null);
    try {
      const response = await workspaceApi.list();
      const list = Array.isArray(response.data) ? response.data : [];
      setWorkspaces(list);
      const savedId = localStorage.getItem(ACTIVE_WORKSPACE_KEY);
      const chosen = list.find((workspace) => workspace.id === savedId) || list[0] || null;
      setCurrentWorkspace(chosen);
      if (chosen) {
        localStorage.setItem(ACTIVE_WORKSPACE_KEY, chosen.id);
      }
    } catch (err) {
      // A 401 means the session is not established yet; the sign-in screen
      // handles that. Anything else is a real failure and stays visible.
      if (err.response?.status !== 401) {
        setError(err.response?.data?.detail?.message || 'Could not load your workspaces.');
      }
    } finally {
      setLoading(false);
      setLoadedFor(user.id);
    }
  }, [user]);

  useEffect(() => {
    if (!authLoading) {
      refresh();
    }
  }, [authLoading, refresh]);

  const selectWorkspace = (workspace) => {
    setCurrentWorkspace(workspace);
    if (workspace) {
      localStorage.setItem(ACTIVE_WORKSPACE_KEY, workspace.id);
    }
  };

  const createWorkspace = async (name, description) => {
    const response = await workspaceApi.create({ name, description });
    const created = response.data;
    setWorkspaces((previous) => [...previous, created]);
    selectWorkspace(created);
    return created;
  };

  // Members are U3's surface. Until it ships, the list is empty and an attempt
  // says so rather than inventing a teammate who does not exist.
  const memberFeature = () => ({
    ok: false,
    message: 'Member management ships with the team unit; no member was added.',
  });

  return (
    <WorkspaceContext.Provider
      value={{
        workspaces,
        workspacesLoaded: Boolean(user) && loadedFor === user.id,
        currentWorkspace,
        selectWorkspace,
        createWorkspace,
        refresh,
        loading,
        error,
        members: [],
        addMember: memberFeature,
        updateMemberRole: memberFeature,
        removeMember: memberFeature,
      }}
    >
      {children}
    </WorkspaceContext.Provider>
  );
};

export const useWorkspace = () => useContext(WorkspaceContext);
