import axios from "axios";

const baseURL = import.meta.env.VITE_API_BASE_URL || "";

export const api = axios.create({
  baseURL,
});

export interface Store {
  id: number;
  name: string;
  location?: string | null;
}

export interface Forecast {
  store_id: number;
  store_name: string;
  product_id: number;
  product_name: string;
  date: string;
  hour: number;
  predicted_quantity: number;
}

export async function fetchStores(): Promise<Store[]> {
  const res = await api.get<Store[]>("/api/stores");
  return res.data;
}

export async function fetchForecasts(params: {
  date: string;
  storeId?: number | null;
}): Promise<Forecast[]> {
  const res = await api.get<Forecast[]>("/api/forecasts", {
    params: {
      forecast_date: params.date,
      store_id: params.storeId ?? undefined,
    },
  });
  return res.data;
}

