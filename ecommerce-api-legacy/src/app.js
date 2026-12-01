const express = require('express');
const { loadConfig } = require('./config');
const { createLogger } = require('./services/logger');
const { PasswordHasher } = require('./services/passwordHasher');
const { PaymentGateway } = require('./services/paymentGateway');
const { openDatabase, createSchema } = require('./models/database');
const { seed } = require('./models/seed');
const { UserModel } = require('./models/userModel');
const { CourseModel } = require('./models/courseModel');
const { EnrollmentModel } = require('./models/enrollmentModel');
const { PaymentModel } = require('./models/paymentModel');
const { AuditLogModel } = require('./models/auditLogModel');
const { FinancialReportModel } = require('./models/financialReportModel');
const { CheckoutController } = require('./controllers/checkoutController');
const { UserController } = require('./controllers/userController');
const { FinancialReportController } = require('./controllers/financialReportController');
const { checkoutRoutes } = require('./routes/checkoutRoutes');
const { adminRoutes } = require('./routes/adminRoutes');
const { userRoutes } = require('./routes/userRoutes');
const { requireAdminToken } = require('./middlewares/adminAuth');
const { createErrorHandler } = require('./middlewares/errorHandler');

/** Composition root: config → services → models → controllers → routes. */
function createApp({ config, db, logger, passwordHasher }) {
    const transaction = db.transaction;
    const users = new UserModel(db);
    const courses = new CourseModel(db);
    const enrollments = new EnrollmentModel(db);
    const payments = new PaymentModel(db);
    const auditLogs = new AuditLogModel(db);
    const financialReports = new FinancialReportModel(db);
    const paymentGateway = new PaymentGateway({ apiKey: config.paymentGatewayKey, logger });

    const checkoutController = new CheckoutController({
        transaction, users, courses, enrollments, payments, auditLogs, paymentGateway, passwordHasher, logger,
    });
    const userController = new UserController({ transaction, users, enrollments });
    const financialReportController = new FinancialReportController({ financialReports });
    const requireAdmin = requireAdminToken(config.adminToken);

    const app = express();
    app.use(express.json());
    app.use('/api', checkoutRoutes({ checkoutController }));
    app.use('/api', adminRoutes({ financialReportController, requireAdmin }));
    app.use('/api', userRoutes({ userController, requireAdmin }));
    app.use(createErrorHandler(logger));
    return app;
}

async function start() {
    const config = loadConfig();
    const logger = createLogger({ level: config.logLevel });
    if (!config.adminToken) logger.warn('ADMIN_TOKEN não configurado; endpoints administrativos bloqueados (403)');

    const passwordHasher = new PasswordHasher();
    const db = openDatabase({ filename: config.databaseFile, verbose: config.isDevelopment });
    await createSchema(db);
    await seed(db, passwordHasher);

    const app = createApp({ config, db, logger, passwordHasher });
    app.listen(config.port, () => logger.info(`LMS API rodando na porta ${config.port}`));
}

if (require.main === module) {
    start().catch((err) => {
        console.error('Falha ao iniciar a aplicação', err);
        process.exit(1);
    });
}

module.exports = { createApp, start };
