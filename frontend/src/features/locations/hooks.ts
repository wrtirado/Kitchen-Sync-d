import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  createLocation,
  deleteLocation,
  listLocationTree,
  updateLocation,
} from "../../api/locations";
import type {
  StorageLocationCreate,
  StorageLocationUpdate,
} from "../../types/api";
import { useAuth } from "../auth/AuthProvider";

export function useLocationTreeQuery(includeInactive = true) {
  const { token } = useAuth();
  return useQuery({
    queryKey: ["locations", { includeInactive }],
    enabled: Boolean(token),
    queryFn: ({ signal }) =>
      listLocationTree(token!, { includeInactive, signal }),
  });
}

export function useCreateLocationMutation() {
  const { token } = useAuth();
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: StorageLocationCreate) =>
      createLocation(token!, payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["locations"] });
    },
  });
}

export function useUpdateLocationMutation() {
  const { token } = useAuth();
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({
      id,
      payload,
    }: {
      id: string;
      payload: StorageLocationUpdate;
    }) => updateLocation(token!, id, payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["locations"] });
    },
  });
}

export function useDeleteLocationMutation() {
  const { token } = useAuth();
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => deleteLocation(token!, id),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["locations"] });
    },
  });
}
