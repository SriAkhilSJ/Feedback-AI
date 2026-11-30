import React, { useCallback, useState } from 'react';
import { Outlet } from 'react-router-dom';
import { useWorkspace } from '../context/WorkspaceContext';
import Sidebar from '../components/Sidebar';
import Navbar from '../components/Navbar';

export default function DashboardLayout() {
  const [menuOpen, setMenuOpen] = useState(false);
  const { currentWorkspace } = useWorkspace();

  // Stable identity: a new function per render made the Sidebar's close effect
  // fire on every render, which closed the drawer as fast as it opened.
  const closeMenu = useCallback(() => setMenuOpen(false), []);
  const openMenu = useCallback(() => setMenuOpen(true), []);

  return (
    <div className="min-h-screen bg-slate-50 dark:bg-slate-950 flex">
      {/* Below lg the sidebar is a drawer: the content never sits under it (NFR13.46). */}
      <Sidebar open={menuOpen} onClose={closeMenu} />

      {menuOpen ? (
        <button
          type="button"
          aria-label="Close the menu"
          onClick={closeMenu}
          className="fixed inset-0 z-30 bg-slate-950/50 lg:hidden"
        />
      ) : null}

      <div className="flex min-h-screen min-w-0 flex-1 flex-col">
        <Navbar onOpenMenu={openMenu} />
        {/* `key` remounts the screen on a tenant switch: a stale figure under a new
            workspace name is the one lie this layout must never tell. */}
        <main
          key={currentWorkspace?.id || currentWorkspace?.workspaceId || 'none'}
          className="mx-auto w-full min-w-0 max-w-7xl flex-1 p-4 sm:p-6 lg:p-8"
        >
          <Outlet />
        </main>
      </div>
    </div>
  );
}
