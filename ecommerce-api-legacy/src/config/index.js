const DEFAULT_PORT = 3000;

function loadConfig(env = process.env) {
    const port = Number.parseInt(env.PORT, 10);
    return Object.freeze({
        port: Number.isInteger(port) && port > 0 ? port : DEFAULT_PORT,
        isDevelopment: env.NODE_ENV === 'development',
        logLevel: env.LOG_LEVEL || 'info',
        databaseFile: env.DATABASE_FILE || ':memory:',
        paymentGatewayKey: env.PAYMENT_GATEWAY_KEY || '',
        // Admin endpoints stay locked (403) while ADMIN_TOKEN is not configured.
        adminToken: env.ADMIN_TOKEN || '',
    });
}

module.exports = { loadConfig };
