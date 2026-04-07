from flask import request, jsonify
from sqlalchemy.exc import SQLAlchemyError
import logging

@app.route('/api/products', methods=['POST'])
def create_product():
    try:
        data = request.get_json()

        # ✅ Validate request body
        if not data:
            return jsonify({"error": "Request body is missing"}), 400

        required_fields = ['name', 'sku', 'warehouse_id']
        for field in required_fields:
            if field not in data:
                return jsonify({"error": f"{field} is required"}), 400

        #  Validate SKU uniqueness
        existing_product = Product.query.filter_by(sku=data['sku']).first()
        if existing_product:
            return jsonify({"error": "SKU already exists"}), 409

        #  Validate price
        try:
            price = float(data.get('price', 0))
            if price < 0:
                raise ValueError
        except ValueError:
            return jsonify({"error": "Price must be a positive number"}), 400

        #  Validate quantity
        try:
            quantity = int(data.get('initial_quantity', 0))
            if quantity < 0:
                raise ValueError
        except ValueError:
            return jsonify({"error": "Quantity must be a non-negative integer"}), 400

        #  Create Product
        product = Product(
            name=data['name'],
            sku=data['sku'],
            price=price
        )

        db.session.add(product)
        db.session.flush()  # Get product.id

        #  Create Inventory
        inventory = Inventory(
            product_id=product.id,
            warehouse_id=data['warehouse_id'],
            quantity=quantity
        )

        db.session.add(inventory)

        #  Commit transaction
        db.session.commit()

        return jsonify({
            "message": "Product created successfully",
            "product": {
                "id": product.id,
                "name": product.name,
                "sku": product.sku,
                "price": product.price,
                "quantity": quantity
            }
        }), 201

    except SQLAlchemyError as db_error:
        db.session.rollback()
        logging.error(f"Database error: {str(db_error)}")
        return jsonify({"error": "Database error occurred"}), 500

    except Exception as e:
        db.session.rollback()
        logging.error(f"Unexpected error: {str(e)}")
        return jsonify({"error": "Internal server error"}), 500