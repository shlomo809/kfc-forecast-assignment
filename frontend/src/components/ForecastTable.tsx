import React from "react";
import type { Forecast } from "../api/client";

interface Props {
  forecasts: Forecast[];
}

export const ForecastTable: React.FC<Props> = ({ forecasts }) => {
  if (!forecasts.length) {
    return <p>No forecast data for this selection.</p>;
  }

  const hasMultipleStores = new Set(forecasts.map((f) => f.store_id)).size > 1;

  const products = Array.from(
    new Map(
      forecasts.map((f) => [
        f.product_id,
        {
          id: f.product_id,
          label: hasMultipleStores
            ? `${f.store_name} - ${f.product_name}`
            : f.product_name,
        },
      ])
    ).values()
  ).sort((a, b) => a.label.localeCompare(b.label));

  const hours = Array.from(new Set(forecasts.map((f) => f.hour))).sort(
    (a, b) => a - b
  );

  const quantityMatrix = new Map<string, number>();
  for (const row of forecasts) {
    quantityMatrix.set(`${row.hour}:${row.product_id}`, row.predicted_quantity);
  }

  return (
    <div className="table-wrapper">
      <table className="forecast-matrix">
        <thead>
          <tr>
            <th className="time-header">Time</th>
            {products.map((product) => (
              <th key={product.id} className="product-header">
                {product.label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {hours.map((hour) => (
            <tr key={hour}>
              <td className="time-cell">{String(hour).padStart(2, "0")}:00</td>
              {products.map((product) => {
                const quantity = quantityMatrix.get(`${hour}:${product.id}`);
                return (
                  <td
                    key={`${hour}-${product.id}`}
                    className="quantity-cell"
                  >
                    {quantity ?? "-"}
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
};

