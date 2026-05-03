const { Pool } = require('pg');

// Database connection pool
const pool = new Pool({
  connectionString: process.env.DATABASE_URL || 'postgresql://biorisk_user:password@localhost:5432/biorisk',
  max: 20,
  idleTimeoutMillis: 30000,
  connectionTimeoutMillis: 2000,
});

// In-memory user storage for demo (replace with actual database queries in production)
const users = new Map();

/**
 * Get user by email
 */
async function getUserByEmail(email) {
  try {
    // For demo, use in-memory storage
    for (const user of users.values()) {
      if (user.email === email) {
        return user;
      }
    }
    return null;

    // Production code with PostgreSQL:
    // const result = await pool.query(
    //   'SELECT * FROM users WHERE email = $1',
    //   [email]
    // );
    // return result.rows[0] || null;
  } catch (error) {
    console.error('Database error:', error);
    throw error;
  }
}

/**
 * Get user by ID
 */
async function getUserById(id) {
  try {
    // For demo, use in-memory storage
    return users.get(id) || null;

    // Production code with PostgreSQL:
    // const result = await pool.query(
    //   'SELECT * FROM users WHERE id = $1',
    //   [id]
    // );
    // return result.rows[0] || null;
  } catch (error) {
    console.error('Database error:', error);
    throw error;
  }
}

/**
 * Create new user
 */
async function createUser(userData) {
  try {
    // For demo, use in-memory storage
    const id = `user_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
    const user = {
      id,
      email: userData.email,
      password_hash: userData.password_hash,
      full_name: userData.full_name,
      role: userData.role || 'user',
      created_at: new Date(),
      updated_at: new Date()
    };
    users.set(id, user);
    return user;

    // Production code with PostgreSQL:
    // const result = await pool.query(
    //   `INSERT INTO users (email, password_hash, full_name, role)
    //    VALUES ($1, $2, $3, $4)
    //    RETURNING id, email, full_name, role, created_at, updated_at`,
    //   [userData.email, userData.password_hash, userData.full_name, userData.role || 'user']
    // );
    // return result.rows[0];
  } catch (error) {
    console.error('Database error:', error);
    throw error;
  }
}

/**
 * Update user
 */
async function updateUser(id, updates) {
  try {
    // For demo, use in-memory storage
    const user = users.get(id);
    if (!user) {
      return null;
    }
    
    const updatedUser = {
      ...user,
      ...updates,
      updated_at: new Date()
    };
    users.set(id, updatedUser);
    return updatedUser;

    // Production code with PostgreSQL:
    // const fields = Object.keys(updates);
    // const values = Object.values(updates);
    // const setClause = fields.map((field, i) => `${field} = $${i + 2}`).join(', ');
    // 
    // const result = await pool.query(
    //   `UPDATE users SET ${setClause}, updated_at = CURRENT_TIMESTAMP
    //    WHERE id = $1
    //    RETURNING id, email, full_name, role, created_at, updated_at`,
    //   [id, ...values]
    // );
    // return result.rows[0] || null;
  } catch (error) {
    console.error('Database error:', error);
    throw error;
  }
}

/**
 * Delete user
 */
async function deleteUser(id) {
  try {
    // For demo, use in-memory storage
    return users.delete(id);

    // Production code with PostgreSQL:
    // const result = await pool.query(
    //   'DELETE FROM users WHERE id = $1 RETURNING id',
    //   [id]
    // );
    // return result.rows.length > 0;
  } catch (error) {
    console.error('Database error:', error);
    throw error;
  }
}

/**
 * Test database connection
 */
async function testConnection() {
  try {
    const result = await pool.query('SELECT NOW()');
    console.log('Database connected successfully:', result.rows[0].now);
    return true;
  } catch (error) {
    console.error('Database connection failed:', error);
    return false;
  }
}

module.exports = {
  pool,
  getUserByEmail,
  getUserById,
  createUser,
  updateUser,
  deleteUser,
  testConnection
};

// Made with Bob
