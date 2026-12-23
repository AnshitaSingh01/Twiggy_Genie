CREATE TABLE IF NOT EXISTS users (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  email TEXT UNIQUE,
  password_hash TEXT,
  diet TEXT NOT NULL CHECK (diet IN ('veg','jain','eggetarian','nonveg')),
  allergens TEXT[] NOT NULL DEFAULT '{}',
  city TEXT NOT NULL,
  address TEXT,
  lat DOUBLE PRECISION,
  lng DOUBLE PRECISION,
  budget INT
);
CREATE TABLE IF NOT EXISTS restaurants (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  city TEXT NOT NULL,
  cuisine TEXT NOT NULL,
  description TEXT,
  lat DOUBLE PRECISION NOT NULL,
  lng DOUBLE PRECISION NOT NULL,
  rating NUMERIC(2,1),
  open_hours TEXT,
  is_open BOOLEAN NOT NULL,
  price_band INT
);
CREATE TABLE IF NOT EXISTS dishes (
  id TEXT PRIMARY KEY,
  restaurant_id TEXT NOT NULL REFERENCES restaurants(id),
  name TEXT NOT NULL,
  veg_type TEXT NOT NULL CHECK (veg_type IN ('veg','egg','nonveg')),
  jain_friendly BOOLEAN NOT NULL,
  spice_level INT NOT NULL,
  allergens TEXT[] NOT NULL DEFAULT '{}',
  price INT NOT NULL,
  prep_minutes INT NOT NULL,
  rating NUMERIC(2,1)
);
CREATE TABLE IF NOT EXISTS carts (
  user_id UUID PRIMARY KEY REFERENCES users(id),
  restaurant_id TEXT REFERENCES restaurants(id),
  version INT NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS cart_items (
  user_id UUID REFERENCES carts(user_id),
  dish_id TEXT REFERENCES dishes(id),
  quantity INT NOT NULL CHECK (quantity > 0),
  PRIMARY KEY (user_id, dish_id)
);
CREATE TABLE IF NOT EXISTS confirmations (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES users(id),
  cart_version INT NOT NULL,
  snapshot JSONB NOT NULL,
  expires_at TIMESTAMPTZ NOT NULL,
  used_at TIMESTAMPTZ
);
CREATE TABLE IF NOT EXISTS orders (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES users(id),
  restaurant_id TEXT NOT NULL REFERENCES restaurants(id),
  confirmation_id UUID NOT NULL UNIQUE REFERENCES confirmations(id),
  items JSONB NOT NULL,
  total INT NOT NULL,
  status TEXT NOT NULL DEFAULT 'PLACED',
  placed_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
