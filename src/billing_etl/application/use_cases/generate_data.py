from billing_etl.application.dto.generation_dto import GenerationRequestDTO, GenerationResultDTO
from billing_etl.domain.repositories.customer_repository import CustomerRepository
from billing_etl.domain.repositories.invoice_repository import InvoiceRepository
from billing_etl.domain.repositories.payment_repository import PaymentRepository
from billing_etl.domain.repositories.subscription_repository import SubscriptionRepository
from billing_etl.domain.repositories.transaction_repository import TransactionRepository
from billing_etl.infrastructure.generators.faker_generator import BillingDataGenerator
from loguru import logger


class GenerateBillingDataUseCase:
    def __init__(
        self,
        customer_repository: CustomerRepository,
        subscription_repository: SubscriptionRepository,
        invoice_repository: InvoiceRepository,
        payment_repository: PaymentRepository,
        transaction_repository: TransactionRepository,
        generator: BillingDataGenerator,
    ) -> None:
        self._customers = customer_repository
        self._subscriptions = subscription_repository
        self._invoices = invoice_repository
        self._payments = payment_repository
        self._transactions = transaction_repository
        self._generator = generator

    def execute(self, request: GenerationRequestDTO) -> GenerationResultDTO:
        logger.info("Starting billing data generation", request=request.model_dump())

        customers = self._generator.generate_customers(request.customers)
        self._customers.add_many(customers)

        subscriptions = self._generator.generate_subscriptions(customers, request.subscriptions)
        self._subscriptions.add_many(subscriptions)

        invoices = self._generator.generate_invoices(customers, subscriptions, request.invoices)
        self._invoices.add_many(invoices)

        payments = self._generator.generate_payments(customers, invoices, request.payments)
        self._payments.add_many(payments)

        transactions = self._generator.generate_transactions(
            customers, payments, request.transactions
        )
        self._transactions.add_many(transactions)

        result = GenerationResultDTO(
            customers_created=len(customers),
            subscriptions_created=len(subscriptions),
            invoices_created=len(invoices),
            payments_created=len(payments),
            transactions_created=len(transactions),
        )
        logger.info("Billing data generation completed", result=result.model_dump())
        return result
