import type { TokenResponse, UserPublic } from "../types/api";
import { apiRequest, setStoredToken } from "./httpClient";

export const authService = {
  async login(email: string, password: string): Promise<TokenResponse> {
    const result = await apiRequest<TokenResponse>("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
    setStoredToken(result.access_token);
    return result;
  },

  async logout(): Promise<void> {
    try {
      await apiRequest<{ message: string }>("/api/auth/logout", { method: "POST" });
    } catch {
      // Still clear local session token
    } finally {
      setStoredToken(null);
    }
  },

  async getCurrentUser(): Promise<UserPublic> {
    return apiRequest<UserPublic>("/api/auth/me");
  },
};
