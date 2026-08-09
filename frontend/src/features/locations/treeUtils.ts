import type { StorageLocationTreeNode } from "../../types/api";

export type FlatLocationOption = {
  id: string;
  name: string;
  depth: number;
  label: string;
  parent_location_id: string | null;
  sort_order: number;
  active: boolean;
};

export function flattenLocationTree(
  nodes: StorageLocationTreeNode[],
  depth = 0,
  prefix = "",
): FlatLocationOption[] {
  const rows: FlatLocationOption[] = [];
  for (const node of nodes) {
    const label = `${prefix}${node.name}`;
    rows.push({
      id: node.id,
      name: node.name,
      depth,
      label,
      parent_location_id: node.parent_location_id,
      sort_order: node.sort_order,
      active: node.active,
    });
    if (node.children.length > 0) {
      rows.push(
        ...flattenLocationTree(node.children, depth + 1, `${prefix}— `),
      );
    }
  }
  return rows;
}

export function collectDescendantIds(
  node: StorageLocationTreeNode,
): Set<string> {
  const ids = new Set<string>();
  const walk = (current: StorageLocationTreeNode) => {
    for (const child of current.children) {
      ids.add(child.id);
      walk(child);
    }
  };
  walk(node);
  return ids;
}

export function findNode(
  nodes: StorageLocationTreeNode[],
  id: string,
): StorageLocationTreeNode | null {
  for (const node of nodes) {
    if (node.id === id) return node;
    const nested = findNode(node.children, id);
    if (nested) return nested;
  }
  return null;
}

export function siblingList(
  tree: StorageLocationTreeNode[],
  node: StorageLocationTreeNode,
): StorageLocationTreeNode[] {
  if (node.parent_location_id === null) return tree;
  const parent = findNode(tree, node.parent_location_id);
  return parent?.children ?? [];
}

export function isInvalidParentTarget(
  tree: StorageLocationTreeNode[],
  locationId: string,
  parentId: string | null,
): boolean {
  if (parentId === null) return false;
  if (parentId === locationId) return true;
  const node = findNode(tree, locationId);
  if (!node) return true;
  return collectDescendantIds(node).has(parentId);
}
