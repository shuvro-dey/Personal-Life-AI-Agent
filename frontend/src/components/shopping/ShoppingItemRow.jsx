import React, { useState } from "react";
import { Check, Trash2, Edit2 } from "lucide-react";
import { useI18n } from "../../context/I18nContext";

export function ShoppingItemRow({
  item,
  onToggle,
  onUpdate,
  onDelete,
}) {
  const { t, formatNumber } = useI18n();
  const [isEditing, setIsEditing] = useState(false);
  const [editName, setEditName] = useState(item.name);
  const [editQty, setEditQty] = useState(item.quantity);
  const [editUnit, setEditUnit] = useState(item.unit);
  const [editPrice, setEditPrice] = useState(item.price !== null ? item.price : "");

  const handleSaveEdit = (e) => {
    e.preventDefault();
    if (!editName.trim()) return;
    onUpdate(item.id, {
      name: editName.trim(),
      quantity: parseFloat(editQty) || 1.0,
      unit: editUnit.trim() || "piece",
      price: editPrice !== "" ? parseFloat(editPrice) : null,
    });
    setIsEditing(false);
  };

  const handleCancelEdit = () => {
    setEditName(item.name);
    setEditQty(item.quantity);
    setEditUnit(item.unit);
    setEditPrice(item.price !== null ? item.price : "");
    setIsEditing(false);
  };

  if (isEditing) {
    return (
      <form onSubmit={handleSaveEdit} className="p-3.5 bg-surface-warm dark:bg-stone-800/50 rounded-card-sm border border-forest-400 flex flex-wrap gap-2 items-center text-xs shadow-subtle">
        <input
          type="text"
          value={editName}
          onChange={(e) => setEditName(e.target.value)}
          className="flex-1 min-w-[140px] h-9 px-2.5 bg-surface-light dark:bg-surface-dark border border-edge-light dark:border-edge-dark rounded-element"
          placeholder={t("shopping.itemNamePlaceholder")}
          autoFocus
        />
        <input
          type="number"
          step="0.1"
          min="0.1"
          value={editQty}
          onChange={(e) => setEditQty(e.target.value)}
          className="w-16 h-9 px-2.5 bg-surface-light dark:bg-surface-dark border border-edge-light dark:border-edge-dark rounded-element"
        />
        <input
          type="text"
          value={editUnit}
          onChange={(e) => setEditUnit(e.target.value)}
          className="w-20 h-9 px-2.5 bg-surface-light dark:bg-surface-dark border border-edge-light dark:border-edge-dark rounded-element"
        />
        <input
          type="number"
          step="1"
          min="0"
          value={editPrice}
          onChange={(e) => setEditPrice(e.target.value)}
          placeholder={t("common.bdt")}
          className="w-24 h-9 px-2.5 bg-surface-light dark:bg-surface-dark border border-edge-light dark:border-edge-dark rounded-element"
        />
        <div className="flex items-center gap-1.5 ml-auto">
          <button
            type="submit"
            className="px-3 py-1.5 bg-forest-700 hover:bg-forest-800 text-white rounded-element font-medium"
          >
            {t("common.save")}
          </button>
          <button
            type="button"
            onClick={handleCancelEdit}
            className="px-2.5 py-1.5 text-ink-secondary hover:text-ink-primary dark:hover:text-stone-200 font-medium"
          >
            {t("common.cancel")}
          </button>
        </div>
      </form>
    );
  }

  const calculatedSubtotal =
    item.price !== null && item.price !== undefined
      ? item.price * item.quantity
      : null;

  return (
    <div
      className={`group flex items-center justify-between p-3.5 rounded-card-sm border transition-colors ${
        item.is_checked
          ? "bg-surface-warm/70 dark:bg-surface-dark/40 border-edge-light/70 dark:border-edge-dark/60 text-ink-muted dark:text-stone-500"
          : "bg-surface-light dark:bg-surface-dark border-edge-light dark:border-edge-dark hover:border-edge-strong dark:hover:border-stone-600 text-ink-primary dark:text-stone-100 shadow-subtle"
      }`}
    >
      <div className="flex items-center gap-3 min-w-0">
        <button
          type="button"
          onClick={() => onToggle(item.id, !item.is_checked)}
          className={`w-[18px] h-[18px] rounded-[5px] flex items-center justify-center border transition-colors shrink-0 cursor-pointer ${
            item.is_checked
              ? "bg-status-success border-status-success text-white"
              : "border-edge-strong dark:border-stone-600 hover:border-forest-700 bg-surface-light dark:bg-stone-800"
          }`}
          aria-label={item.is_checked ? "Mark uncompleted" : "Mark completed"}
        >
          {item.is_checked && <Check className="w-3 h-3 stroke-[2.5]" />}
        </button>

        <div className="min-w-0">
          <p
            className={`text-sm font-medium truncate ${
              item.is_checked ? "line-through text-ink-muted dark:text-stone-500" : ""
            }`}
          >
            {item.name}
          </p>
          <p className="text-xs text-ink-secondary dark:text-stone-400">
            {formatNumber(item.quantity)} {item.unit}
            {item.price !== null && (
              <span className="ml-2 font-mono text-[11px] text-ink-secondary dark:text-stone-300">
                @{formatNumber(item.price)} {t("common.bdt")}
              </span>
            )}
          </p>
        </div>
      </div>

      <div className="flex items-center gap-3 shrink-0 ml-4">
        {calculatedSubtotal !== null && (
          <span
            className={`text-xs font-semibold tabular-nums font-mono px-2.5 py-1 rounded-element ${
              item.is_checked
                ? "text-ink-muted bg-stone-100 dark:bg-stone-800/50"
                : "text-forest-800 dark:text-forest-200 bg-forest-50/70 dark:bg-forest-900/30"
            }`}
          >
            {formatNumber(calculatedSubtotal.toFixed(0))} {t("common.bdt")}
          </span>
        )}

        <div className="flex items-center gap-1 opacity-80 group-hover:opacity-100 transition-opacity">
          <button
            type="button"
            onClick={() => setIsEditing(true)}
            className="p-1.5 text-ink-muted hover:text-forest-700 dark:hover:text-forest-300 hover:bg-forest-50 dark:hover:bg-forest-900/30 rounded-element transition-colors"
            aria-label="Edit item"
          >
            <Edit2 className="w-3.5 h-3.5" />
          </button>
          <button
            type="button"
            onClick={() => onDelete(item.id, item.name)}
            className="p-1.5 text-ink-muted hover:text-status-danger hover:bg-red-50 dark:hover:bg-red-950/30 rounded-element transition-colors"
            aria-label="Delete item"
          >
            <Trash2 className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>
    </div>
  );
}
