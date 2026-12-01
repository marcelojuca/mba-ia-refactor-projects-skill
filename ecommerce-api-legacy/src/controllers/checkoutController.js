const { BadRequestError, NotFoundError } = require('./errors');
const { validateCheckout } = require('./validators');
const { PaymentStatus } = require('../models/paymentModel');

class CheckoutController {
    constructor({ transaction, users, courses, enrollments, payments, auditLogs, paymentGateway, passwordHasher, logger }) {
        Object.assign(this, { transaction, users, courses, enrollments, payments, auditLogs, paymentGateway, passwordHasher, logger });
    }

    async checkout(payload) {
        const { name, email, password, courseId, cardNumber } = validateCheckout(payload);

        const course = await this.courses.findActiveById(courseId);
        if (!course) throw new NotFoundError('Curso não encontrado');

        const { approved } = await this.paymentGateway.charge({ cardNumber, amount: course.price });
        if (!approved) throw new BadRequestError('Pagamento recusado');

        // User (if new) + enrollment + payment + audit log are written atomically.
        const { userId, enrollmentId } = await this.transaction(async () => {
            const existing = await this.users.findByEmail(email);
            const buyerId = existing ? existing.id : await this.users.create({
                name,
                email,
                passwordHash: await this.passwordHasher.hash(password ?? this.passwordHasher.randomPassword()),
            });
            const newEnrollmentId = await this.enrollments.create({ userId: buyerId, courseId });
            await this.payments.create({ enrollmentId: newEnrollmentId, amount: course.price, status: PaymentStatus.PAID });
            await this.auditLogs.record(`Checkout curso ${courseId} por ${buyerId}`);
            return { userId: buyerId, enrollmentId: newEnrollmentId };
        });

        this.logger.info(`Checkout concluído: curso ${course.title}, usuário ${userId}, matrícula ${enrollmentId}`);
        return { enrollmentId };
    }
}

module.exports = { CheckoutController };
