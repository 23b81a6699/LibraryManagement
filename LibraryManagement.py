import os
from supabase import create_client, Client #pip install supabase
from dotenv import load_dotenv # pip install python-dotenv
from datetime import datetime, timedelta
 
load_dotenv()
 
url = os.getenv("SUPABASE_URL")
key = os.getenv("SUPABASE_KEY")
sb: Client = create_client(url, key)
 
def register_member(name, email):
    return sb.table("members").insert({"name": name, "email": email}).execute().data

def add_book(title ,author, category, stock):
    payload = {"title":title ,"author": author, "category": category, "stock": stock}
    resp = sb.table("books").insert(payload).execute()
    return resp.data

def list_book() :
    return sb.table("books").select("*").execute().data

def search_books(keyword):
    return sb.table("books").select("*").or_(
        f"title.ilike.%{keyword}%,author.ilike.%{keyword}%,category.ilike.%{keyword}%"
    ).execute().data
  
def member_details(member_id):
    member = sb.table("members").select("*").eq("member_id", member_id).execute().data
    borrowed = (
        sb.table("borrow_records")
        .select("*, books(title)")
        .eq("member_id", member_id)
        .is_("return_date", None)
        .execute()
        .data
    )
    return {"member": member, "borrowed_books": borrowed}

def update_book_stock(book_id, new_stock):
    return sb.table("books").update({"stock": new_stock}).eq("book_id", book_id).execute().data

def update_member_email(member_id, new_email):
    return sb.table("members").update({"email": new_email}).eq("member_id", member_id).execute().data

def delete_member(member_id):
    sb.table("borrow_records").delete().eq("member_id", member_id).execute()
    return sb.table("members").delete().eq("member_id", member_id).execute().data

def delete_book(book_id):
    borrowed = sb.table("borrow_records").select("*").eq("book_id", book_id).is_("return_date", None).execute().data
    if borrowed:
        return {"error": "Cannot delete book that is currently borrowed."}
    return sb.table("books").delete().eq("book_id", book_id).execute().data

def borrow_book(member_id, book_id):
    book = sb.table("books").select("*").eq("book_id", book_id).execute().data
    if not book:
        return {"error": "Book not found"}
    if book[0]["stock"] <= 0:
        return {"error": "Book not available"}
    sb.table("books").update({"stock": book[0]["stock"] - 1}).eq("book_id", book_id).execute()
    record = sb.table("borrow_records").insert({"member_id": member_id, "book_id": book_id}).execute().data
    return {"success": "Book borrowed successfully", "record": record}

def return_book(record_id):
    record = sb.table("borrow_records").select("*").eq("record_id", record_id).execute().data
    if not record or record[0]["return_date"]:
        return {"error": "Invalid record or already returned"}
    book_id = record[0]["book_id"]
    sb.table("borrow_records").update({"return_date": datetime.now().isoformat()}).eq("record_id", record_id).execute()
    current_stock = sb.table("books").select("stock").eq("book_id", book_id).execute().data[0]["stock"]
    sb.table("books").update({"stock": current_stock + 1}).eq("book_id", book_id).execute()
    return {"success": "Book returned successfully"}

def overdue_members():
    two_weeks_ago = (datetime.now() - timedelta(days=14)).isoformat()
    return sb.table("borrow_records").select("*, members(name)").lt("borrow_date", two_weeks_ago).is_("return_date", None).execute().data

def books_borrowed_count():
    records = sb.table("borrow_records").select("member_id").execute().data
    counts = {}
    for r in records:
        mid = r["member_id"]
        counts[mid] = counts.get(mid, 0) + 1
    return [{"member_id": k, "count": v} for k, v in counts.items()]


if __name__ == "__main__":
        print("---Library Management Menu---")
        print("1. Add Member")
        print("2. Add Book")
        print("3. List All Books")
        print("4. Search Books")
        print("5. Borrow Book")
        print("6. Return Book")
        print("7. Update Book Stock")
        print("8. Update Member Email")
        print("9. Delete Member")
        print("10. Delete Book")
        print("11. Show Member Details")
        print("12. Overdue Members")
        print("13. Books Borrowed Count")
        print("0. Exit")

        while(True) :
            ch = input("Enter your choice :")
        
            if ch == "1" :
                name = input("Enter member name: ")
                email = input("Enter member email: ")
                print(register_member(name, email))

            elif ch == "2":
                title = input("Enter book title: ")
                author = input("Enter author: ")
                category = input("Enter category: ")
                stock = int(input("Enter stock: "))
                print(add_book(title, author, category, stock))

            elif ch == "3":
                print("List of Books:\n")
                books = list_book()
                print("book_id  |  title  |  author  |  stock  ")
                for b in books:
                    print(f"{b['book_id']} | {b['title']} | {b['author']} | {b['stock']}")
        
            elif ch == "4":
                keyword = input("Enter keyword to search: ")
                results = search_books(keyword)
                for b in results:
                    print(f"{b['title']} by {b['author']} ({b['stock']} available)")
        
            elif ch == "5":
                mid = input("Enter menber ID: ")
                book_id = input("Enter book ID:")
                print(borrow_book(mid , book_id))
               
            elif ch == "6":
                record_id = input("Enter borrow record ID: ")
                print(return_book(record_id))
        
            elif ch == "7":
                book_id = input("Enter book ID: ")
                new_stock = int(input("Enter new stock value: "))
                print(update_book_stock(book_id, new_stock))
        
            elif ch == "8":
                member_id = input("Enter member ID: ")
                new_email = input("Enter new email: ")
                print(update_member_email(member_id, new_email))
        
            elif ch == "9":
                member_id = input("Enter member ID to delete: ")
                print(delete_member(member_id))
        
            elif ch == "10":
                book_id = input("Enter book ID to delete: ")
                print(delete_book(book_id))
        
            elif ch == "11":
                member_id = input("Enter member ID: ")
                details = member_details(member_id)
                print("Member:", details["member"])
                print("Borrowed Books:", details["borrowed_books"])
        
            elif ch == "12":
                print(overdue_members())
        
            elif ch == "13":
                counts = books_borrowed_count()
                print("\nBooks Borrowed Count per Member:")
                if counts:
                    for c in counts:
                        print(f"Member {c['member_id']} → {c['count']} books")
                else:
                    print("No borrow records found.")

        
            elif ch == "0":
                print("Exiting Library!!")
                break
        
            else:
                print("Invalid choice. Please try again.")
