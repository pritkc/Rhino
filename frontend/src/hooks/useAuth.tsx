import React, { createContext, useContext, useEffect, useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import toast from 'react-hot-toast';
import { apiService } from '../services/api';
import { AuthToken, User } from '../types';

interface AuthContextType {
  user: User | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  login: (code: string, state: string) => Promise<void>;
  logout: () => Promise<void>;
  refreshToken: () => Promise<void>;
  revokeAccess: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [isAuthenticated, setIsAuthenticated] = useState<boolean>(false);
  const [user, setUser] = useState<User | null>(null);
  const queryClient = useQueryClient();

  // Check authentication status on mount
  const { isLoading: isCheckingAuth } = useQuery({
    queryKey: ['auth', 'me'],
    queryFn: async () => {
      try {
        if (!apiService.isAuthenticated()) {
          throw new Error('No token found');
        }
        const authData = await apiService.getCurrentUser();
        setUser(authData.user);
        setIsAuthenticated(true);
        return authData;
      } catch (error) {
        setUser(null);
        setIsAuthenticated(false);
        throw error;
      }
    },
    retry: false,
    refetchOnMount: true,
    refetchOnWindowFocus: false,
  });

  const login = async (code: string, state: string) => {
    try {
      const authData = await apiService.handleAuthCallback(code, state);
      setUser(authData.user);
      setIsAuthenticated(true);
      
      // Update query cache
      queryClient.setQueryData(['auth', 'me'], authData);
      
      toast.success('Successfully logged in!');
    } catch (error: any) {
      console.error('Login error:', error);
      toast.error(error.response?.data?.detail || 'Login failed');
      throw error;
    }
  };

  const logout = async () => {
    try {
      await apiService.logout();
    } catch (error) {
      console.error('Logout error:', error);
    } finally {
      setUser(null);
      setIsAuthenticated(false);
      queryClient.clear();
      toast.success('Successfully logged out');
    }
  };

  const refreshToken = async () => {
    try {
      const authData = await apiService.refreshToken();
      setUser(authData.user);
      setIsAuthenticated(true);
      
      // Update query cache
      queryClient.setQueryData(['auth', 'me'], authData);
    } catch (error) {
      console.error('Token refresh error:', error);
      setUser(null);
      setIsAuthenticated(false);
      queryClient.clear();
      throw error;
    }
  };

  const revokeAccess = async () => {
    try {
      await apiService.revokeAccess();
      setUser(null);
      setIsAuthenticated(false);
      queryClient.clear();
      toast.success('Access revoked successfully');
    } catch (error: any) {
      console.error('Revoke access error:', error);
      toast.error(error.response?.data?.detail || 'Failed to revoke access');
      throw error;
    }
  };

  const value: AuthContextType = {
    user,
    isAuthenticated,
    isLoading: isCheckingAuth,
    login,
    logout,
    refreshToken,
    revokeAccess,
  };

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};



