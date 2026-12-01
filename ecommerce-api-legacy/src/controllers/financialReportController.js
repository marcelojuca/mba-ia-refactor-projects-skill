class FinancialReportController {
    constructor({ financialReports }) {
        this.financialReports = financialReports;
    }

    getReportRows() {
        return this.financialReports.fetchRows();
    }
}

module.exports = { FinancialReportController };
