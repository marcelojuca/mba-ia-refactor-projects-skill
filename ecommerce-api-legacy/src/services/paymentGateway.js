// Simulated payment gateway adapter: cards starting with this prefix are approved.
const APPROVED_CARD_PREFIX = '4';

function maskCard(cardNumber) {
    return `****${cardNumber.slice(-4)}`;
}

class PaymentGateway {
    constructor({ apiKey, logger }) {
        this.apiKey = apiKey;
        this.logger = logger;
        if (!apiKey) logger.warn('PAYMENT_GATEWAY_KEY não configurada; gateway em modo simulado');
    }

    async charge({ cardNumber, amount }) {
        const approved = cardNumber.startsWith(APPROVED_CARD_PREFIX);
        this.logger.info(`Pagamento ${approved ? 'aprovado' : 'recusado'} para cartão ${maskCard(cardNumber)} (valor ${amount})`);
        return { approved };
    }
}

module.exports = { PaymentGateway, APPROVED_CARD_PREFIX };
