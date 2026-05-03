const jwt = require('jsonwebtoken');
const authController = require('../controllers/authController');

const JWT_SECRET = process.env.JWT_SECRET || 'your-secret-key-change-this';

/**
 * Authentication middleware
 * Verifies JWT token and attaches user info to request
 */
module.exports = (req, res, next) => {
  try {
    // Get token from header
    const authHeader = req.headers.authorization;
    
    if (!authHeader) {
      return res.status(401).json({
        error: 'No token provided',
        message: 'Authorization header is required'
      });
    }

    // Extract token (format: "Bearer <token>")
    const parts = authHeader.split(' ');
    
    if (parts.length !== 2 || parts[0] !== 'Bearer') {
      return res.status(401).json({
        error: 'Invalid token format',
        message: 'Token must be in format: Bearer <token>'
      });
    }

    const token = parts[1];

    // Check if token is blacklisted
    if (authController.isTokenBlacklisted(token)) {
      return res.status(401).json({
        error: 'Token invalidated',
        message: 'This token has been logged out'
      });
    }

    // Verify token
    jwt.verify(token, JWT_SECRET, (err, decoded) => {
      if (err) {
        if (err.name === 'TokenExpiredError') {
          return res.status(401).json({
            error: 'Token expired',
            message: 'Please refresh your token or login again'
          });
        }
        
        return res.status(401).json({
          error: 'Invalid token',
          message: 'Token verification failed'
        });
      }

      // Attach user info and token to request
      req.user = {
        id: decoded.id,
        email: decoded.email,
        role: decoded.role
      };
      req.token = token;

      next();
    });

  } catch (error) {
    console.error('Auth middleware error:', error);
    res.status(500).json({
      error: 'Authentication error',
      message: error.message
    });
  }
};

// Made with Bob
