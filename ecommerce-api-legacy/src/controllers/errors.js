class AppError extends Error {
    constructor(message, status) {
        super(message);
        this.name = this.constructor.name;
        this.status = status;
    }
}

class BadRequestError extends AppError {
    constructor(message = 'Bad Request') { super(message, 400); }
}

class ForbiddenError extends AppError {
    constructor(message = 'Acesso negado') { super(message, 403); }
}

class NotFoundError extends AppError {
    constructor(message = 'Não encontrado') { super(message, 404); }
}

class ConflictError extends AppError {
    constructor(message) { super(message, 409); }
}

module.exports = { AppError, BadRequestError, ForbiddenError, NotFoundError, ConflictError };
