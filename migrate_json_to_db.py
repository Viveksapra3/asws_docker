"""
Migrate Existing JSON Data to PostgreSQL
Converts data/courses/course_output.json to database tables

Usage:
    python migrate_json_to_db.py
"""

import os
import sys
import json
import shutil
import logging
from datetime import datetime
from typing import Dict, List, Any
import psycopg2
from psycopg2.extras import Json
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

class JSONToDBMigrator:
    """Migrates JSON course data to PostgreSQL"""
    
    def __init__(self, database_url: str):
        self.database_url = database_url
        self.conn = None
        self.cursor = None
        
    def connect(self):
        """Connect to PostgreSQL database"""
        try:
            self.conn = psycopg2.connect(self.database_url)
            self.cursor = self.conn.cursor()
            logging.info("✅ Connected to PostgreSQL database")
        except Exception as e:
            logging.error(f"❌ Failed to connect to database: {e}")
            raise
    
    def close(self):
        """Close database connection"""
        if self.cursor:
            self.cursor.close()
        if self.conn:
            self.conn.close()
        logging.info("Database connection closed")
    
    def backup_json_files(self):
        """Create backup of JSON files"""
        backup_dir = f"data/backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        try:
            os.makedirs(backup_dir, exist_ok=True)
            
            # Backup courses
            if os.path.exists("data/courses"):
                shutil.copytree("data/courses", f"{backup_dir}/courses")
                logging.info(f"✅ Backed up courses to {backup_dir}/courses")
            
            # Backup quizzes
            if os.path.exists("data/quizzes"):
                shutil.copytree("data/quizzes", f"{backup_dir}/quizzes")
                logging.info(f"✅ Backed up quizzes to {backup_dir}/quizzes")
            
            # Backup quiz answers
            if os.path.exists("data/quiz_answers"):
                shutil.copytree("data/quiz_answers", f"{backup_dir}/quiz_answers")
                logging.info(f"✅ Backed up quiz answers to {backup_dir}/quiz_answers")
            
            return backup_dir
            
        except Exception as e:
            logging.error(f"❌ Failed to create backup: {e}")
            raise
    
    def load_json_data(self, filepath: str) -> Any:
        """Load JSON file"""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            logging.info(f"✅ Loaded {filepath}")
            return data
        except Exception as e:
            logging.error(f"❌ Failed to load {filepath}: {e}")
            return None
    
    def create_default_user(self):
        """Create default teacher user for existing courses"""
        try:
            self.cursor.execute("""
                INSERT INTO users (user_id, email, full_name, role, is_active)
                VALUES ('system_teacher', 'system@profai.com', 'System Teacher', 'teacher', true)
                ON CONFLICT (user_id) DO NOTHING
                RETURNING id
            """)
            self.conn.commit()
            logging.info("✅ Created default teacher user")
        except Exception as e:
            logging.error(f"⚠️  Failed to create default user: {e}")
            self.conn.rollback()
    
    def migrate_course(self, course_data: Dict) -> int:
        """
        Migrate a single course to database
        Returns the database ID of the inserted course
        """
        try:
            # Extract course metadata
            course_id = course_data.get('course_id', 1)
            title = course_data.get('course_title', 'Untitled Course')
            
            # Insert course
            self.cursor.execute("""
                INSERT INTO courses (
                    course_id, title, created_by, status, metadata, created_at
                )
                VALUES (%s, %s, %s, %s, %s, NOW())
                ON CONFLICT (course_id) DO UPDATE SET
                    title = EXCLUDED.title,
                    updated_at = NOW()
                RETURNING id, course_id
            """, (
                course_id,
                title,
                'system_teacher',
                'active',
                Json({'original_json': True})
            ))
            
            db_id, db_course_id = self.cursor.fetchone()
            self.conn.commit()
            
            logging.info(f"✅ Migrated course: {title} (ID: {db_course_id})")
            return db_course_id
            
        except Exception as e:
            logging.error(f"❌ Failed to migrate course: {e}")
            self.conn.rollback()
            raise
    
    def migrate_modules(self, course_id: int, modules: List[Dict]):
        """Migrate course modules"""
        try:
            for module in modules:
                week = module.get('week', 1)
                title = module.get('title', f'Week {week}')
                description = module.get('description', '')
                objectives = module.get('learning_objectives', [])
                
                # Insert module
                self.cursor.execute("""
                    INSERT INTO modules (
                        course_id, week, title, description, 
                        learning_objectives, order_index, created_at
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, NOW())
                    ON CONFLICT (course_id, week) DO UPDATE SET
                        title = EXCLUDED.title,
                        description = EXCLUDED.description,
                        learning_objectives = EXCLUDED.learning_objectives
                    RETURNING id
                """, (
                    course_id,
                    week,
                    title,
                    description,
                    objectives if objectives else [],
                    week
                ))
                
                module_id = self.cursor.fetchone()[0]
                
                # Migrate topics for this module
                sub_topics = module.get('sub_topics', [])
                self.migrate_topics(module_id, sub_topics)
                
                logging.info(f"  ✅ Migrated module: Week {week} - {title}")
            
            self.conn.commit()
            
        except Exception as e:
            logging.error(f"❌ Failed to migrate modules: {e}")
            self.conn.rollback()
            raise
    
    def migrate_topics(self, module_id: int, topics: List[Dict]):
        """Migrate module topics"""
        try:
            for idx, topic in enumerate(topics):
                title = topic.get('title', f'Topic {idx + 1}')
                content = topic.get('content', '')
                
                # Insert topic
                self.cursor.execute("""
                    INSERT INTO topics (
                        module_id, title, content, order_index, created_at
                    )
                    VALUES (%s, %s, %s, %s, NOW())
                    RETURNING id
                """, (
                    module_id,
                    title,
                    content,
                    idx + 1
                ))
                
                # Don't commit here, will commit at module level
                
        except Exception as e:
            logging.error(f"❌ Failed to migrate topics: {e}")
            raise
    
    def migrate_quiz(self, quiz_id: str, quiz_data: Dict):
        """Migrate a quiz"""
        try:
            # Extract quiz metadata
            course_id = quiz_data.get('course_id', 1)
            module_week = quiz_data.get('module_week')
            title = quiz_data.get('title', 'Quiz')
            quiz_type = quiz_data.get('quiz_type', 'module')
            
            # Get module_id if module quiz
            module_id = None
            if module_week is not None:
                self.cursor.execute("""
                    SELECT id FROM modules 
                    WHERE course_id = %s AND week = %s
                    LIMIT 1
                """, (course_id, module_week))
                result = self.cursor.fetchone()
                if result:
                    module_id = result[0]
            
            # Insert quiz
            self.cursor.execute("""
                INSERT INTO quizzes (
                    quiz_id, course_id, module_id, title, quiz_type, created_at
                )
                VALUES (%s, %s, %s, %s, %s, NOW())
                ON CONFLICT (quiz_id) DO UPDATE SET
                    title = EXCLUDED.title
                RETURNING id
            """, (
                quiz_id,
                course_id,
                module_id,
                title,
                quiz_type
            ))
            
            db_quiz_id = self.cursor.fetchone()[0]
            
            # Migrate questions
            questions = quiz_data.get('questions', [])
            self.migrate_quiz_questions(quiz_id, questions)
            
            self.conn.commit()
            logging.info(f"✅ Migrated quiz: {quiz_id}")
            
        except Exception as e:
            logging.error(f"❌ Failed to migrate quiz {quiz_id}: {e}")
            self.conn.rollback()
    
    def migrate_quiz_questions(self, quiz_id: str, questions: List[Dict]):
        """Migrate quiz questions"""
        try:
            for question in questions:
                q_num = question.get('question_number', 1)
                q_text = question.get('question', '')
                options = question.get('options', {})
                correct = question.get('correct_answer', 'A')
                explanation = question.get('explanation', '')
                
                # Insert question
                self.cursor.execute("""
                    INSERT INTO quiz_questions (
                        quiz_id, question_number, question_text,
                        options, correct_answer, explanation, created_at
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, NOW())
                    ON CONFLICT (quiz_id, question_number) DO UPDATE SET
                        question_text = EXCLUDED.question_text,
                        options = EXCLUDED.options,
                        correct_answer = EXCLUDED.correct_answer
                """, (
                    quiz_id,
                    q_num,
                    q_text,
                    Json(options),
                    correct,
                    explanation
                ))
            
        except Exception as e:
            logging.error(f"❌ Failed to migrate quiz questions: {e}")
            raise
    
    def run_migration(self):
        """Run complete migration"""
        logging.info("="*60)
        logging.info("Starting JSON to Database Migration")
        logging.info("="*60)
        
        try:
            # Step 1: Backup
            logging.info("\n📦 Step 1: Creating backup...")
            backup_dir = self.backup_json_files()
            
            # Step 2: Connect to database
            logging.info("\n🔌 Step 2: Connecting to database...")
            self.connect()
            
            # Step 3: Create default user
            logging.info("\n👤 Step 3: Creating default users...")
            self.create_default_user()
            
            # Step 4: Migrate courses
            logging.info("\n📚 Step 4: Migrating courses...")
            courses_file = "data/courses/course_output.json"
            
            if os.path.exists(courses_file):
                courses_data = self.load_json_data(courses_file)
                
                # Handle both single course and multi-course formats
                if isinstance(courses_data, dict) and 'course_title' in courses_data:
                    # Single course format
                    courses_list = [courses_data]
                elif isinstance(courses_data, list):
                    # Multi-course format
                    courses_list = courses_data
                else:
                    courses_list = []
                
                for course_data in courses_list:
                    course_id = self.migrate_course(course_data)
                    modules = course_data.get('modules', [])
                    if modules:
                        self.migrate_modules(course_id, modules)
                
                logging.info(f"✅ Migrated {len(courses_list)} course(s)")
            else:
                logging.warning(f"⚠️  No courses file found at {courses_file}")
            
            # Step 5: Migrate quizzes
            logging.info("\n📝 Step 5: Migrating quizzes...")
            quizzes_dir = "data/quizzes"
            
            if os.path.exists(quizzes_dir):
                quiz_files = [f for f in os.listdir(quizzes_dir) if f.endswith('.json')]
                
                for quiz_file in quiz_files:
                    quiz_path = os.path.join(quizzes_dir, quiz_file)
                    quiz_data = self.load_json_data(quiz_path)
                    
                    if quiz_data:
                        quiz_id = quiz_file.replace('.json', '')
                        self.migrate_quiz(quiz_id, quiz_data)
                
                logging.info(f"✅ Migrated {len(quiz_files)} quiz(zes)")
            else:
                logging.warning(f"⚠️  No quizzes directory found")
            
            # Step 6: Verify migration
            logging.info("\n✅ Step 6: Verifying migration...")
            self.verify_migration()
            
            logging.info("\n"+"="*60)
            logging.info("🎉 Migration completed successfully!")
            logging.info("="*60)
            logging.info(f"📦 Backup saved to: {backup_dir}")
            logging.info("🗄️  Database updated with all courses and quizzes")
            logging.info("\n✅ You can now use the database!")
            
        except Exception as e:
            logging.error(f"\n❌ Migration failed: {e}")
            raise
        finally:
            self.close()
    
    def verify_migration(self):
        """Verify data was migrated correctly"""
        try:
            # Count courses
            self.cursor.execute("SELECT COUNT(*) FROM courses")
            course_count = self.cursor.fetchone()[0]
            logging.info(f"  📚 Courses: {course_count}")
            
            # Count modules
            self.cursor.execute("SELECT COUNT(*) FROM modules")
            module_count = self.cursor.fetchone()[0]
            logging.info(f"  📖 Modules: {module_count}")
            
            # Count topics
            self.cursor.execute("SELECT COUNT(*) FROM topics")
            topic_count = self.cursor.fetchone()[0]
            logging.info(f"  📄 Topics: {topic_count}")
            
            # Count quizzes
            self.cursor.execute("SELECT COUNT(*) FROM quizzes")
            quiz_count = self.cursor.fetchone()[0]
            logging.info(f"  📝 Quizzes: {quiz_count}")
            
            # Count quiz questions
            self.cursor.execute("SELECT COUNT(*) FROM quiz_questions")
            question_count = self.cursor.fetchone()[0]
            logging.info(f"  ❓ Quiz Questions: {question_count}")
            
            # Show sample course
            self.cursor.execute("""
                SELECT course_id, title 
                FROM courses 
                ORDER BY created_at DESC 
                LIMIT 1
            """)
            result = self.cursor.fetchone()
            if result:
                logging.info(f"  📌 Latest course: {result[1]} (ID: {result[0]})")
            
        except Exception as e:
            logging.error(f"❌ Verification failed: {e}")


def main():
    """Main entry point"""
    # Get database URL from environment
    database_url = os.getenv('DATABASE_URL')
    
    if not database_url:
        print("❌ ERROR: DATABASE_URL not set in .env file")
        print("\nPlease add to .env:")
        print("DATABASE_URL=postgresql://user:pass@host/db?sslmode=require")
        sys.exit(1)
    
    print("\n🚀 JSON to PostgreSQL Migration")
    print("="*60)
    print(f"Database: {database_url.split('@')[1].split('/')[0]}")
    print("="*60)
    
    confirm = input("\n⚠️  This will migrate JSON data to database. Continue? (yes/no): ")
    
    if confirm.lower() != 'yes':
        print("❌ Migration cancelled")
        sys.exit(0)
    
    # Run migration
    migrator = JSONToDBMigrator(database_url)
    migrator.run_migration()


if __name__ == "__main__":
    main()
