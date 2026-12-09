export interface User {
  id: number;
  email: string;
  telegram_id: number | null;
  is_admin: boolean;
  is_active: boolean;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
}

export interface Category {
  id: number;
  name: string;
  slug: string;
}

export interface Product {
  id: number;
  name: string;
  description: string | null;
  price: string; // Decimal из FastAPI приходит строкой, например "120000.00"
  image_url: string | null;
  stock_quantity: number;
  is_active: boolean;
  category_id: number;
  created_at: string;
  category: Category;
}

export interface ProductListResponse {
  items: Product[];
  total: number;
  limit: number;
  offset: number;
}

export type BookingStatus =
  | 'pending_confirmation'
  | 'confirmed'
  | 'completed'
  | 'expired'
  | 'cancelled';

export interface BookingProductShort {
  id: number;
  name: string;
  price: string;
  image_url: string | null;
}

export interface Booking {
  id: number;
  user_id: number;
  product_id: number;
  quantity: number;
  status: BookingStatus;
  expires_at: string;
  created_at: string;
  product: BookingProductShort;
}

export interface StoreInfo {
  id: number;
  name: string;
  address: string;
  phone: string;
  email: string;
  telegram_url: string | null;
  working_hours: string;
  about: string | null;
}
