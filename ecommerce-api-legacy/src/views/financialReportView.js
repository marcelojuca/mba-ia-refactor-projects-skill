const { PaymentStatus } = require('../models/paymentModel');

/** Groups report rows into `[{ course, revenue, students: [{ student, paid }] }]`. */
function financialReport(rows) {
    const byCourse = new Map();
    for (const row of rows) {
        if (!byCourse.has(row.course_id)) {
            byCourse.set(row.course_id, { course: row.course, revenue: 0, students: [] });
        }
        if (row.enrollment_id === null) continue;

        const entry = byCourse.get(row.course_id);
        if (row.status === PaymentStatus.PAID) entry.revenue += row.amount;
        entry.students.push({ student: row.student, paid: row.amount ?? 0 });
    }
    return [...byCourse.values()];
}

module.exports = { financialReport };
