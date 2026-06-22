import os
from supabase import create_client
from dotenv import load_dotenv

load_dotenv()

supabase = create_client(
    os.getenv("SUPABASE_URL"),
    os.getenv("SUPABASE_ANON_KEY")
)

def fetch_products_as_documents():
    products_res = supabase.table("products").select("""
        id, name, slug, hsn_code, description, short_description,
        category:categories(name),
        specs:product_specs(spec_key, spec_value)
    """).eq("is_active", True).execute()

    documents = []

    for product in products_res.data:
        # Product basic info
        text = f"""
Product: {product['name']}
Category: {product['category']['name'] if product['category'] else 'N/A'}
HSN Code: {product['hsn_code'] or 'N/A'}
Description: {product['description'] or ''}
Summary: {product['short_description'] or ''}
"""
        # Specs add pannurom
        if product.get('specs'):
            text += "\nSpecifications:\n"
            for spec in product['specs']:
                text += f"- {spec['spec_key']}: {spec['spec_value']}\n"

        documents.append({
            "content": text.strip(),
            "metadata": {
                "product_id": product['id'],
                "product_name": product['name'],
                "slug": product['slug'],
                "source": "product"
            }
        })

    return documents


def fetch_categories_as_documents():
    cats_res = supabase.table("categories").select("*").eq("is_active", True).execute()

    documents = []
    for cat in cats_res.data:
        text = f"""
Category: {cat['name']}
Description: {cat['description'] or ''}
URL: /products?category={cat['slug']}
"""
        documents.append({
            "content": text.strip(),
            "metadata": {
                "category_id": cat['id'],
                "category_name": cat['name'],
                "source": "category"
            }
        })

    return documents


def fetch_all_documents():
    products = fetch_products_as_documents()
    categories = fetch_categories_as_documents()

    # Static company info
    static_docs = [
        {
            "content": """
Company: Aachari International Exim Pvt Ltd
Location: Tamil Nadu, India
Business: Agricultural products and handicrafts export
Markets: Middle East, Asia, Europe
Contact: Fill the enquiry form on our website
Certifications: APEDA, FSSAI, ISO 22000:2018
Payment Terms: TT (Telegraphic Transfer), LC (Letter of Credit)
Packaging: Customizable as per buyer requirements
MOQ: Minimum order quantity varies by product
""".strip(),
            "metadata": {"source": "company_info"}
        },
        {
            "content": """
How to enquire: Visit our website and fill the enquiry form with your name, email, phone, country, city, product needed, and message. Our team will contact you within 24 hours.
Export process: We handle documentation, quality check, packaging, and logistics.
Bulk orders: Available for all products with competitive pricing.
""".strip(),
            "metadata": {"source": "enquiry_info"}
        }
    ]

    return products + categories + static_docs

    print(f"Total documents: {len(products + categories + static_docs)}")