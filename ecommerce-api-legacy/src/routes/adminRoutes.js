const express = require('express');
const { asyncHandler } = require('../middlewares/asyncHandler');
const { financialReport } = require('../views/financialReportView');

function adminRoutes({ financialReportController, requireAdmin }) {
    const router = express.Router();

    router.get('/admin/financial-report', requireAdmin, asyncHandler(async (req, res) => {
        const rows = await financialReportController.getReportRows();
        res.json(financialReport(rows));
    }));

    return router;
}

module.exports = { adminRoutes };
