const crypto = require('crypto');
const { promisify } = require('util');

const scrypt = promisify(crypto.scrypt);
const KEY_LENGTH = 64;
const SALT_BYTES = 16;
const RANDOM_PASSWORD_BYTES = 24;

class PasswordHasher {
    async hash(password) {
        const salt = crypto.randomBytes(SALT_BYTES).toString('hex');
        const derived = await scrypt(password, salt, KEY_LENGTH);
        return `scrypt$${salt}$${derived.toString('hex')}`;
    }

    // Used when a buyer omits the password: no predictable default credential.
    randomPassword() {
        return crypto.randomBytes(RANDOM_PASSWORD_BYTES).toString('base64url');
    }
}

module.exports = { PasswordHasher };
