import React from "react";
import type { Store } from "../api/client";

interface Props {
  stores: Store[];
  selectedStoreId: number | null;
  onChange: (storeId: number | null) => void;
}

export const StoreSelector: React.FC<Props> = ({
  stores,
  selectedStoreId,
  onChange,
}) => {
  return (
    <label className="field">
      <span className="label">Store</span>
      <select
        value={selectedStoreId ?? ""}
        onChange={(e) =>
          onChange(e.target.value ? Number(e.target.value) : null)
        }
      >
        <option value="">All stores</option>
        {stores.map((s) => (
          <option key={s.id} value={s.id}>
            {s.name}
          </option>
        ))}
      </select>
    </label>
  );
};

