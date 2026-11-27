import React, { createContext, useContext, useState, useEffect } from 'react';
import { supabase, isSupabaseConfigured } from '../services/supabaseClient';
import { authApi } from '../services/api';

const AuthContext = createContext({});

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [session, setSession] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    // Check initial Supabase session
    if (isSupabaseConfigured) {
      supabase.auth.getSession().then(({ data: { session } }) => {
        setSession(session);
        setUser(session?.user ?? null);
        if (session?.access_token) {
          localStorage.setItem('supabase_auth_token', session.access_token);
        }
        setLoading(false);
      });

      const { data: { subscription } } = supabase.auth.onAuthStateChange((_event, session) => {
        setSession(session);
        setUser(session?.user ?? null);
        if (session?.access_token) {
          localStorage.setItem('supabase_auth_token', session.access_token);
        } else {
          localStorage.removeItem('supabase_auth_token');
        }
        setLoading(false);
      });

      return () => subscription.unsubscribe();
    } else {
      // In demo/dev mode without Supabase keys
      const savedUser = localStorage.getItem('demo_user');
      if (savedUser) {
        setUser(JSON.parse(savedUser));
      } else {
        // Default demo profile for instant evaluation
        const defaultUser = {
          id: 'demo-analyst-id',
          email: 'analyst@lunetron.com',
          user_metadata: { full_name: 'Lunetron Analyst', company_name: 'Lunetron Web Services' }
        };
        setUser(defaultUser);
        localStorage.setItem('demo_user', JSON.stringify(defaultUser));
      }
      setLoading(false);
    }
  }, []);

  const login = async (email, password) => {
    if (isSupabaseConfigured) {
      const { data, error } = await supabase.auth.signInWithPassword({ email, password });
      if (error) throw error;
      return data;
    } else {
      const demoUser = {
        id: 'demo-user-id',
        email,
        user_metadata: { full_name: email.split('@')[0], company_name: 'Demo Workspace' }
      };
      setUser(demoUser);
      localStorage.setItem('demo_user', JSON.stringify(demoUser));
      return { user: demoUser };
    }
  };

  const register = async (email, password, fullName, companyName) => {
    if (isSupabaseConfigured) {
      const { data, error } = await supabase.auth.signUp({
        email,
        password,
        options: {
          data: { full_name: fullName, company_name: companyName }
        }
      });
      if (error) throw error;
      return data;
    } else {
      const newUser = {
        id: `user-${Date.now()}`,
        email,
        user_metadata: { full_name: fullName, company_name: companyName }
      };
      setUser(newUser);
      localStorage.setItem('demo_user', JSON.stringify(newUser));
      return { user: newUser };
    }
  };

  const logout = async () => {
    if (isSupabaseConfigured) {
      await supabase.auth.signOut();
    }
    localStorage.removeItem('supabase_auth_token');
    localStorage.removeItem('demo_user');
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, session, loading, login, register, logout, isSupabaseConfigured }}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => useContext(AuthContext);
