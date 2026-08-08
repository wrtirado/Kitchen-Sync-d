import { useMutation } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";
import { loginRequest } from "../../api/auth";
import { paths } from "../../routes/paths";
import type { LoginRequest } from "../../types/api";
import { useAuth } from "./AuthProvider";

export function useLoginMutation() {
  const { setSession } = useAuth();
  const navigate = useNavigate();

  return useMutation({
    mutationFn: (payload: LoginRequest) => loginRequest(payload),
    onSuccess: (data) => {
      setSession(data.access_token);
      navigate(paths.home, { replace: true });
    },
  });
}

export function useLogoutAction() {
  const { logout } = useAuth();
  const navigate = useNavigate();

  return async () => {
    await logout();
    navigate(paths.login, { replace: true });
  };
}
