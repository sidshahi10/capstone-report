// Run in mongosh after connecting to MongoDB
use library_management
db.createCollection("book_reviews")
db.book_reviews.insertMany([
  {book_id:1, book_title:"Clean Code", reviewer:"Aarav", rating:5, review:"Practical and useful for software developers.", created_on:"2026-12-01"},
  {book_id:2, book_title:"1984", reviewer:"Diya", rating:4, review:"A thought-provoking classic.", created_on:"2026-12-01"},
  {book_id:5, book_title:"The Alchemist", reviewer:"Kabir", rating:5, review:"An inspiring and easy read.", created_on:"2026-12-01"}
])
db.book_reviews.createIndex({book_id:1})
db.book_reviews.createIndex({rating:-1})
db.book_reviews.find({book_id:1})
db.book_reviews.aggregate([
 {$group:{_id:"$book_title",average_rating:{$avg:"$rating"},review_count:{$sum:1}}},
 {$sort:{average_rating:-1}}
])
