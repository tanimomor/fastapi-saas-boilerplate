from core.documents.repository import DocumentRepository
from modules.orders.domain.models import Order


class OrderRepository(DocumentRepository[Order]):
    model = Order
