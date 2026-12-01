function checkoutSuccess({ enrollmentId }) {
    return { msg: 'Sucesso', enrollment_id: enrollmentId };
}

module.exports = { checkoutSuccess };
