import { FormEvent, useEffect, useMemo, useState } from "react";
import { ApiError } from "../../api/client";
import type { StorageLocationTreeNode } from "../../types/api";
import {
  useCreateLocationMutation,
  useDeleteLocationMutation,
  useLocationTreeQuery,
  useUpdateLocationMutation,
} from "./hooks";
import {
  flattenLocationTree,
  isInvalidParentTarget,
  siblingList,
} from "./treeUtils";

type LocationNodeProps = {
  node: StorageLocationTreeNode;
  depth: number;
  tree: StorageLocationTreeNode[];
  expanded: Set<string>;
  toggleExpanded: (id: string) => void;
  busyId: string | null;
  editingId: string | null;
  editName: string;
  setEditName: (value: string) => void;
  addingChildFor: string | null;
  childName: string;
  setChildName: (value: string) => void;
  movingId: string | null;
  moveParentId: string;
  setMoveParentId: (value: string) => void;
  flatOptions: ReturnType<typeof flattenLocationTree>;
  onStartRename: (node: StorageLocationTreeNode) => void;
  onSaveRename: (node: StorageLocationTreeNode) => void;
  onCancelRename: () => void;
  onStartAddChild: (node: StorageLocationTreeNode) => void;
  onSaveAddChild: (parent: StorageLocationTreeNode) => void;
  onCancelAddChild: () => void;
  onStartMove: (node: StorageLocationTreeNode) => void;
  onSaveMove: (node: StorageLocationTreeNode) => void;
  onCancelMove: () => void;
  onMoveSibling: (node: StorageLocationTreeNode, direction: -1 | 1) => void;
  onSetActive: (node: StorageLocationTreeNode, active: boolean) => void;
  onDelete: (node: StorageLocationTreeNode) => void;
};

function LocationNode({
  node,
  depth,
  tree,
  expanded,
  toggleExpanded,
  busyId,
  editingId,
  editName,
  setEditName,
  addingChildFor,
  childName,
  setChildName,
  movingId,
  moveParentId,
  setMoveParentId,
  flatOptions,
  onStartRename,
  onSaveRename,
  onCancelRename,
  onStartAddChild,
  onSaveAddChild,
  onCancelAddChild,
  onStartMove,
  onSaveMove,
  onCancelMove,
  onMoveSibling,
  onSetActive,
  onDelete,
}: LocationNodeProps) {
  const isBusy = busyId === node.id;
  const isEditing = editingId === node.id;
  const isAddingChild = addingChildFor === node.id;
  const isMoving = movingId === node.id;
  const hasChildren = node.children.length > 0;
  const isExpanded = expanded.has(node.id);
  const siblings = siblingList(tree, node);
  const siblingIndex = siblings.findIndex((item) => item.id === node.id);

  const parentOptions = flatOptions.filter(
    (option) => !isInvalidParentTarget(tree, node.id, option.id),
  );

  return (
    <li
      className={node.active ? "tree-node" : "tree-node tree-node-muted"}
      style={{ marginLeft: depth === 0 ? 0 : "1rem" }}
    >
      <div className="manage-row tree-row">
        <div className="manage-row-main tree-row-main">
          {hasChildren ? (
            <button
              type="button"
              className="ghost-button tree-toggle"
              aria-expanded={isExpanded}
              aria-label={isExpanded ? `Collapse ${node.name}` : `Expand ${node.name}`}
              onClick={() => toggleExpanded(node.id)}
            >
              {isExpanded ? "▾" : "▸"}
            </button>
          ) : (
            <span className="tree-toggle-spacer" aria-hidden="true" />
          )}

          {isEditing ? (
            <input
              value={editName}
              onChange={(event) => setEditName(event.target.value)}
              disabled={isBusy}
              aria-label={`Rename ${node.name}`}
            />
          ) : (
            <div>
              <strong>{node.name}</strong>
              <p className="manage-meta">
                Sort {node.sort_order}
                {" · "}
                <span className={node.active ? "pill pill-ok" : "pill pill-muted"}>
                  {node.active ? "Active" : "Inactive"}
                </span>
              </p>
            </div>
          )}
        </div>

        <div className="manage-row-actions">
          <button
            type="button"
            className="ghost-button"
            disabled={siblingIndex <= 0 || isBusy}
            onClick={() => onMoveSibling(node, -1)}
          >
            Up
          </button>
          <button
            type="button"
            className="ghost-button"
            disabled={siblingIndex < 0 || siblingIndex >= siblings.length - 1 || isBusy}
            onClick={() => onMoveSibling(node, 1)}
          >
            Down
          </button>

          {isEditing ? (
            <>
              <button
                type="button"
                className="primary-button"
                disabled={isBusy}
                onClick={() => onSaveRename(node)}
              >
                Save
              </button>
              <button
                type="button"
                className="ghost-button"
                disabled={isBusy}
                onClick={onCancelRename}
              >
                Cancel
              </button>
            </>
          ) : (
            <button
              type="button"
              className="ghost-button"
              disabled={isBusy}
              onClick={() => onStartRename(node)}
            >
              Rename
            </button>
          )}

          <button
            type="button"
            className="ghost-button"
            disabled={isBusy}
            onClick={() => onStartAddChild(node)}
          >
            Add child
          </button>

          {isMoving ? (
            <>
              <label className="inline-select-label">
                Parent
                <select
                  value={moveParentId}
                  onChange={(event) => setMoveParentId(event.target.value)}
                  disabled={isBusy}
                  aria-label={`Move ${node.name} to parent`}
                >
                  <option value="">Top level</option>
                  {parentOptions.map((option) => (
                    <option key={option.id} value={option.id}>
                      {option.label}
                    </option>
                  ))}
                </select>
              </label>
              <button
                type="button"
                className="primary-button"
                disabled={isBusy}
                onClick={() => onSaveMove(node)}
              >
                Move
              </button>
              <button
                type="button"
                className="ghost-button"
                disabled={isBusy}
                onClick={onCancelMove}
              >
                Cancel
              </button>
            </>
          ) : (
            <button
              type="button"
              className="ghost-button"
              disabled={isBusy}
              onClick={() => onStartMove(node)}
            >
              Move
            </button>
          )}

          {node.active ? (
            <button
              type="button"
              className="ghost-button"
              disabled={isBusy}
              onClick={() => onSetActive(node, false)}
            >
              Deactivate
            </button>
          ) : (
            <button
              type="button"
              className="ghost-button"
              disabled={isBusy}
              onClick={() => onSetActive(node, true)}
            >
              Reactivate
            </button>
          )}
          <button
            type="button"
            className="ghost-button"
            disabled={isBusy}
            onClick={() => onDelete(node)}
          >
            Delete
          </button>
        </div>
      </div>

      {isAddingChild && (
        <form
          className="tree-inline-form"
          onSubmit={(event) => {
            event.preventDefault();
            onSaveAddChild(node);
          }}
        >
          <input
            value={childName}
            onChange={(event) => setChildName(event.target.value)}
            placeholder={`Child of ${node.name}`}
            aria-label={`New child under ${node.name}`}
            disabled={isBusy}
          />
          <button type="submit" className="primary-button" disabled={isBusy}>
            Add
          </button>
          <button
            type="button"
            className="ghost-button"
            disabled={isBusy}
            onClick={onCancelAddChild}
          >
            Cancel
          </button>
        </form>
      )}

      {hasChildren && isExpanded && (
        <ul className="tree-children">
          {node.children.map((child) => (
            <LocationNode
              key={child.id}
              node={child}
              depth={depth + 1}
              tree={tree}
              expanded={expanded}
              toggleExpanded={toggleExpanded}
              busyId={busyId}
              editingId={editingId}
              editName={editName}
              setEditName={setEditName}
              addingChildFor={addingChildFor}
              childName={childName}
              setChildName={setChildName}
              movingId={movingId}
              moveParentId={moveParentId}
              setMoveParentId={setMoveParentId}
              flatOptions={flatOptions}
              onStartRename={onStartRename}
              onSaveRename={onSaveRename}
              onCancelRename={onCancelRename}
              onStartAddChild={onStartAddChild}
              onSaveAddChild={onSaveAddChild}
              onCancelAddChild={onCancelAddChild}
              onStartMove={onStartMove}
              onSaveMove={onSaveMove}
              onCancelMove={onCancelMove}
              onMoveSibling={onMoveSibling}
              onSetActive={onSetActive}
              onDelete={onDelete}
            />
          ))}
        </ul>
      )}
    </li>
  );
}

export function LocationManagementPage() {
  const treeQuery = useLocationTreeQuery(true);
  const createMutation = useCreateLocationMutation();
  const updateMutation = useUpdateLocationMutation();
  const deleteMutation = useDeleteLocationMutation();

  const [expanded, setExpanded] = useState<Set<string>>(new Set());
  const [rootName, setRootName] = useState("");
  const [rootError, setRootError] = useState<string | null>(null);
  const [rowError, setRowError] = useState<string | null>(null);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editName, setEditName] = useState("");
  const [addingChildFor, setAddingChildFor] = useState<string | null>(null);
  const [childName, setChildName] = useState("");
  const [movingId, setMovingId] = useState<string | null>(null);
  const [moveParentId, setMoveParentId] = useState("");

  const tree = treeQuery.data ?? [];
  const flatOptions = useMemo(() => flattenLocationTree(tree), [tree]);

  useEffect(() => {
    if (!treeQuery.data?.length || expanded.size > 0) return;
    const next = new Set<string>();
    const seedExpand = (nodes: StorageLocationTreeNode[], depth: number) => {
      for (const node of nodes) {
        if (depth < 2 && node.children.length > 0) {
          next.add(node.id);
          seedExpand(node.children, depth + 1);
        }
      }
    };
    seedExpand(treeQuery.data, 0);
    setExpanded(next);
  }, [treeQuery.data, expanded.size]);

  function toggleExpanded(id: string) {
    setExpanded((current) => {
      const next = new Set(current);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  }

  async function onAddRoot(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setRootError(null);
    const name = rootName.trim();
    if (!name) {
      setRootError("Name is required");
      return;
    }
    try {
      await createMutation.mutateAsync({ name, parent_location_id: null });
      setRootName("");
    } catch (error) {
      setRootError(
        error instanceof ApiError ? error.message : "Unable to add location",
      );
    }
  }

  function startRename(node: StorageLocationTreeNode) {
    setEditingId(node.id);
    setEditName(node.name);
    setAddingChildFor(null);
    setMovingId(null);
    setRowError(null);
  }

  async function saveRename(node: StorageLocationTreeNode) {
    const name = editName.trim();
    if (!name) {
      setRowError("Name is required");
      return;
    }
    setBusyId(node.id);
    setRowError(null);
    try {
      await updateMutation.mutateAsync({ id: node.id, payload: { name } });
      setEditingId(null);
    } catch (error) {
      setRowError(
        error instanceof ApiError ? error.message : "Unable to rename location",
      );
    } finally {
      setBusyId(null);
    }
  }

  function startAddChild(node: StorageLocationTreeNode) {
    setAddingChildFor(node.id);
    setChildName("");
    setEditingId(null);
    setMovingId(null);
    setRowError(null);
    setExpanded((current) => new Set(current).add(node.id));
  }

  async function saveAddChild(parent: StorageLocationTreeNode) {
    const name = childName.trim();
    if (!name) {
      setRowError("Child name is required");
      return;
    }
    setBusyId(parent.id);
    setRowError(null);
    try {
      await createMutation.mutateAsync({
        name,
        parent_location_id: parent.id,
      });
      setAddingChildFor(null);
      setChildName("");
    } catch (error) {
      setRowError(
        error instanceof ApiError ? error.message : "Unable to add child location",
      );
    } finally {
      setBusyId(null);
    }
  }

  function startMove(node: StorageLocationTreeNode) {
    setMovingId(node.id);
    setMoveParentId(node.parent_location_id ?? "");
    setEditingId(null);
    setAddingChildFor(null);
    setRowError(null);
  }

  async function saveMove(node: StorageLocationTreeNode) {
    const parentId = moveParentId || null;
    if (isInvalidParentTarget(tree, node.id, parentId)) {
      setRowError("Cannot move a location under itself or one of its descendants.");
      return;
    }
    setBusyId(node.id);
    setRowError(null);
    try {
      await updateMutation.mutateAsync({
        id: node.id,
        payload: { parent_location_id: parentId },
      });
      setMovingId(null);
    } catch (error) {
      setRowError(
        error instanceof ApiError ? error.message : "Unable to move location",
      );
    } finally {
      setBusyId(null);
    }
  }

  async function moveSibling(node: StorageLocationTreeNode, direction: -1 | 1) {
    const siblings = siblingList(tree, node);
    const index = siblings.findIndex((item) => item.id === node.id);
    const swapWith = siblings[index + direction];
    if (!swapWith) return;

    setBusyId(node.id);
    setRowError(null);
    try {
      await updateMutation.mutateAsync({
        id: node.id,
        payload: { sort_order: swapWith.sort_order },
      });
      await updateMutation.mutateAsync({
        id: swapWith.id,
        payload: { sort_order: node.sort_order },
      });
    } catch (error) {
      setRowError(
        error instanceof ApiError ? error.message : "Unable to reorder location",
      );
    } finally {
      setBusyId(null);
    }
  }

  async function setActive(node: StorageLocationTreeNode, active: boolean) {
    setBusyId(node.id);
    setRowError(null);
    try {
      await updateMutation.mutateAsync({
        id: node.id,
        payload: { active },
      });
    } catch (error) {
      setRowError(
        error instanceof ApiError
          ? error.message
          : "Unable to update location status",
      );
    } finally {
      setBusyId(null);
    }
  }

  async function removeLocation(node: StorageLocationTreeNode) {
    if (
      !window.confirm(
        `Delete “${node.name}”? This cannot be undone. Child locations and inventory lots must be gone first.`,
      )
    ) {
      return;
    }
    setBusyId(node.id);
    setRowError(null);
    try {
      await deleteMutation.mutateAsync(node.id);
    } catch (error) {
      setRowError(
        error instanceof ApiError ? error.message : "Unable to delete location",
      );
    } finally {
      setBusyId(null);
    }
  }

  return (
    <section className="page catalog-page">
      <p className="brand-kicker">Catalog</p>
      <h2>Storage locations</h2>
      <p className="lede">
        Household storage tree seeded for you — nest freezers under Garage,
        rename to match the house, deactivate unused spots, or delete ones
        with no children or inventory lots.
      </p>

      <form className="catalog-form inline-add-form" onSubmit={onAddRoot}>
        <label>
          Add top-level location
          <div className="inline-add-row">
            <input
              value={rootName}
              onChange={(event) => setRootName(event.target.value)}
              placeholder="e.g. Shed"
              disabled={createMutation.isPending}
            />
            <button
              type="submit"
              className="primary-button"
              disabled={createMutation.isPending}
            >
              {createMutation.isPending ? "Adding…" : "Add"}
            </button>
          </div>
        </label>
        {rootError && <p className="form-error">{rootError}</p>}
      </form>

      {treeQuery.isPending && <p className="status">Loading locations…</p>}
      {treeQuery.isError && (
        <p className="status">
          <strong data-status="error">Could not load locations.</strong>
        </p>
      )}
      {rowError && <p className="form-error">{rowError}</p>}

      {treeQuery.isSuccess && tree.length === 0 && (
        <p className="status">No locations yet. Add a top-level location to begin.</p>
      )}

      {treeQuery.isSuccess && tree.length > 0 && (
        <ul className="tree-list">
          {tree.map((node) => (
            <LocationNode
              key={node.id}
              node={node}
              depth={0}
              tree={tree}
              expanded={expanded}
              toggleExpanded={toggleExpanded}
              busyId={busyId}
              editingId={editingId}
              editName={editName}
              setEditName={setEditName}
              addingChildFor={addingChildFor}
              childName={childName}
              setChildName={setChildName}
              movingId={movingId}
              moveParentId={moveParentId}
              setMoveParentId={setMoveParentId}
              flatOptions={flatOptions}
              onStartRename={startRename}
              onSaveRename={(current) => void saveRename(current)}
              onCancelRename={() => setEditingId(null)}
              onStartAddChild={startAddChild}
              onSaveAddChild={(parent) => void saveAddChild(parent)}
              onCancelAddChild={() => setAddingChildFor(null)}
              onStartMove={startMove}
              onSaveMove={(current) => void saveMove(current)}
              onCancelMove={() => setMovingId(null)}
              onMoveSibling={(current, direction) =>
                void moveSibling(current, direction)
              }
              onSetActive={(current, active) => void setActive(current, active)}
              onDelete={(current) => void removeLocation(current)}
            />
          ))}
        </ul>
      )}
    </section>
  );
}
