CREATE TABLE profiles (
  id UUID PRIMARY KEY,
  role_level INTEGER NOT NULL
);

CREATE TABLE preferences (
  user_id UUID PRIMARY KEY,
  FOREIGN KEY (user_id) REFERENCES profiles(id)
);
