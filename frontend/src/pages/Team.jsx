import React, { useEffect, useState } from 'react';
import Panel from '../components/Panel';
import StateBlock from '../components/StateBlock';
import { memberApi, workspaceApi } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { useWorkspace } from '../context/WorkspaceContext';

const ROLE_LABEL = { owner: 'Owner', admin: 'Admin', member: 'Member' };

/**
 * The team screen: the caller's own row, role and removal for the rows the API
 * returns, and the owner-only delete with a typed confirmation (BR12.6–BR12.10).
 *
 * A hidden control is courtesy; the API's 403 is the rule. Nothing here decides a
 * permission on its own.
 */
export default function Team() {
  const { user, logout } = useAuth();
  const { currentWorkspace: activeWorkspace } = useWorkspace();
  const [members, setMembers] = useState([]);
  const [error, setError] = useState(null);
  const [pending, setPending] = useState(true);
  const [confirmSlug, setConfirmSlug] = useState('');
  const [notice, setNotice] = useState(null);

  const workspaceId = activeWorkspace?.id;
  const role = activeWorkspace?.role;

  async function load() {
    if (!workspaceId) {
      setPending(false);
      return;
    }
    try {
      setPending(true);
      setError(null);
      setMembers((await memberApi.list(workspaceId)).data || []);
    } catch (caught) {
      setError(caught);
    } finally {
      setPending(false);
    }
  }

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [workspaceId]);

  async function changeRole(member, nextRole) {
    const previous = member.role;
    setMembers((rows) => rows.map((row) => (row.memberId === member.memberId ? { ...row, role: nextRole } : row)));
    try {
      await memberApi.changeRole(workspaceId, member.memberId, nextRole);
    } catch (caught) {
      setMembers((rows) => rows.map((row) => (row.memberId === member.memberId ? { ...row, role: previous } : row)));
      setNotice(caught.message);
    }
  }

  async function remove(member) {
    if (!window.confirm(`Remove ${member.userId} from this workspace?`)) return;
    try {
      await memberApi.remove(workspaceId, member.memberId);
      setMembers((rows) => rows.filter((row) => row.memberId !== member.memberId));
    } catch (caught) {
      setNotice(caught.message);
    }
  }

  async function deleteWorkspace() {
    try {
      await workspaceApi.remove(workspaceId, activeWorkspace.slug);
      await logout();
    } catch (caught) {
      setNotice(caught.message);
    }
  }

  const canManage = role === 'owner' || role === 'admin';

  return (
    <div className="space-y-4">
      <h1 className="t-ink text-lg font-semibold">Team</h1>
      <StateBlock
        state={error ? 'error' : pending ? 'loading' : 'populated'}
        error={error}
        onRetry={load}
        loadingLabel="Loading the team…"
      >
        <Panel title="Members" caption={`Your role: ${ROLE_LABEL[role] || role || 'unknown'}`}>
          {notice ? <p className="mb-2 text-xs t-neg">{notice}</p> : null}
          <ul className="divide-y divide-line">
            {members.map((member) => {
              const isSelf = member.userId === user?.id;
              const isOwnerRow = member.role === 'owner';
              return (
                <li key={member.memberId} className="flex items-center justify-between gap-2 py-2 text-xs">
                  <span className="t-ink truncate">
                    {member.userId}
                    {isSelf ? <span className="ml-1 text-slate-500">(you)</span> : null}
                  </span>
                  <span className="flex items-center gap-2">
                    <span className="t-muted rounded border border-line px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wide">
                      {ROLE_LABEL[member.role] || member.role}
                    </span>
                    {canManage && !isOwnerRow ? (
                      <>
                        <select
                          aria-label={`Role for ${member.userId}`}
                          value={member.role}
                          onChange={(event) => changeRole(member, event.target.value)}
                          className="t-ink rounded border border-line bg-surface px-1 py-0.5 text-[11px]"
                        >
                          <option value="admin">Admin</option>
                          <option value="member">Member</option>
                        </select>
                        <button
                          type="button"
                          onClick={() => remove(member)}
                          className="t-neg rounded border border-line px-2 py-0.5 text-[11px]"
                        >
                          Remove
                        </button>
                      </>
                    ) : null}
                  </span>
                </li>
              );
            })}
          </ul>
          {members.length === 1 ? (
            <p className="t-muted mt-2 text-[11px]">You are the only member of this workspace.</p>
          ) : null}
        </Panel>
      </StateBlock>

      {role === 'owner' ? (
        <Panel title="Delete this workspace" caption="Everything in it is removed" minHeight="min-h-[8rem]">
          <p className="t-muted mb-2 text-xs">
            This removes the feedback records, themes, recommendations, reports and the workspace itself.
            Type the workspace slug to confirm.
          </p>
          <input
            value={confirmSlug}
            onChange={(event) => setConfirmSlug(event.target.value)}
            placeholder={activeWorkspace?.slug || 'workspace slug'}
            aria-label="Workspace slug"
            className="t-ink w-64 rounded border border-line bg-surface px-2 py-1 text-xs"
          />
          <button
            type="button"
            disabled={confirmSlug !== activeWorkspace?.slug}
            onClick={deleteWorkspace}
            className="ml-2 rounded bg-rose-700 px-3 py-1 text-xs text-white disabled:opacity-40"
          >
            Delete workspace
          </button>
        </Panel>
      ) : null}
    </div>
  );
}
