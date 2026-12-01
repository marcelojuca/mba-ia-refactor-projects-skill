const { ConflictError, NotFoundError } = require('./errors');
const { parseUserId } = require('./validators');

class UserController {
    constructor({ transaction, users, enrollments }) {
        Object.assign(this, { transaction, users, enrollments });
    }

    /** Enrollments and payments are history: a referenced user is never deleted (409). */
    async deleteUser(rawId) {
        const userId = parseUserId(rawId);
        await this.transaction(async () => {
            const user = await this.users.findById(userId);
            if (!user) throw new NotFoundError('Usuário não encontrado');
            if (await this.enrollments.countByUser(userId) > 0) {
                throw new ConflictError('Usuário possui matrículas/pagamentos; não pode ser removido');
            }
            await this.users.delete(userId);
        });
    }
}

module.exports = { UserController };
