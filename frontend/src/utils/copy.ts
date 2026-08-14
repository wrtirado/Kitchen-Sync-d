export const copy = {
  qtyPositive: "Quantity must be greater than zero.",
  required: "This field is required.",
  nonzeroQty: "Enter a nonzero quantity.",
  pickFoodItem: "Pick a food item.",
  purchaseOk: "Purchase recorded. FIFO lots were created from this trip.",
  adjustOk: "Inventory adjusted. Actual remaining lots changed.",
  plannedOk: "Meal planned. Allocated quantities now reduce Available.",
  cookedOk: "Meal marked cooked. FIFO lots were issued and Actual cost is stored.",
  wasteOk: "Waste recorded. FIFO cost of discarded stock was written off.",
  shoppingHint: "Shopping list shows Shortfall plus any manual items. Checkoff is not a purchase.",
} as const;
