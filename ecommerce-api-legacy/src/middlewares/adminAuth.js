const crypto = require('crypto');
const { ForbiddenError } = require('../controllers/errors');

const digest = (value) => crypto.createHash('sha256').update(value).digest();

/** Static admin token guard (`X-Admin-Token`). Locked when no token is configured. */
function requireAdminToken(adminToken) {
    const expected = adminToken ? digest(adminToken) : null;
    return (req, res, next) => {
        const provided = req.get('X-Admin-Token') || '';
        if (!expected || !crypto.timingSafeEqual(digest(provided), expected)) {
            return next(new ForbiddenError('Acesso negado'));
        }
        return next();
    };
}

module.exports = { requireAdminToken };
