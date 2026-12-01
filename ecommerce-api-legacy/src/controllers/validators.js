const { BadRequestError, NotFoundError } = require('./errors');

const isNonEmptyString = (value) => typeof value === 'string' && value.trim() !== '';

function toPositiveInteger(value) {
    if (typeof value === 'number') return Number.isInteger(value) && value > 0 ? value : null;
    if (typeof value === 'string' && /^\d+$/.test(value)) {
        const parsed = Number(value);
        return parsed > 0 ? parsed : null;
    }
    return null;
}

/** Validates the public checkout payload (`usr`, `eml`, `pwd`, `c_id`, `card`). */
function validateCheckout(body) {
    const { usr, eml, pwd, c_id: rawCourseId, card } = body ?? {};
    const courseId = toPositiveInteger(rawCourseId);

    const valid = isNonEmptyString(usr)
        && isNonEmptyString(eml)
        && isNonEmptyString(card)
        && courseId !== null
        && (pwd === undefined || pwd === null || typeof pwd === 'string');
    if (!valid) throw new BadRequestError('Bad Request');

    return {
        name: usr,
        email: eml,
        password: pwd || null,
        courseId,
        cardNumber: card,
    };
}

function parseUserId(rawId) {
    const id = toPositiveInteger(rawId);
    if (id === null) throw new NotFoundError('Usuário não encontrado');
    return id;
}

module.exports = { validateCheckout, parseUserId };
