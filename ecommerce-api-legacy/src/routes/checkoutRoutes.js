const express = require('express');
const { asyncHandler } = require('../middlewares/asyncHandler');
const { checkoutSuccess } = require('../views/checkoutView');

function checkoutRoutes({ checkoutController }) {
    const router = express.Router();

    router.post('/checkout', asyncHandler(async (req, res) => {
        const result = await checkoutController.checkout(req.body);
        res.status(200).json(checkoutSuccess(result));
    }));

    return router;
}

module.exports = { checkoutRoutes };
