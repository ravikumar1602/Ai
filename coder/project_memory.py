"""
Project Structure Memory System for JarvisCoder
Learns and remembers project structures for unknown project types
"""

import json
import sqlite3
from pathlib import Path
from datetime import datetime
from loguru import logger

class ProjectMemory:
    def __init__(self, db_path="C:/JARVIS/coder/project_memory.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_database()
    
    def _init_database(self):
        """Initialize the project memory database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Create tables
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS project_structures (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_type TEXT NOT NULL,
                technology TEXT NOT NULL,
                structure_data TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                usage_count INTEGER DEFAULT 1,
                success_rate REAL DEFAULT 1.0
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS project_keywords (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_type TEXT NOT NULL,
                keyword TEXT NOT NULL,
                weight REAL DEFAULT 1.0,
                FOREIGN KEY (project_type) REFERENCES project_structures(project_type)
            )
        """)
        
        conn.commit()
        conn.close()
    
    def learn_project_structure(self, project_request: str, technology: str, 
                               project_type: str, structure_data: dict):
        """Learn and store a new project structure"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Check if structure already exists
        cursor.execute("""
            SELECT id, usage_count FROM project_structures 
            WHERE project_type = ? AND technology = ?
        """, (project_type, technology))
        
        existing = cursor.fetchone()
        
        if existing:
            # Update existing structure
            cursor.execute("""
                UPDATE project_structures 
                SET usage_count = usage_count + 1,
                    structure_data = ?,
                    created_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (json.dumps(structure_data), existing[0]))
        else:
            # Insert new structure
            cursor.execute("""
                INSERT INTO project_structures (project_type, technology, structure_data)
                VALUES (?, ?, ?)
            """, (project_type, technology, json.dumps(structure_data)))
        
        # Extract and store keywords
        self._extract_keywords(project_request, project_type, cursor)
        
        conn.commit()
        conn.close()
        
        logger.info(f"Learned project structure: {project_type} ({technology})")
    
    def _extract_keywords(self, request: str, project_type: str, cursor):
        """Extract keywords from project request"""
        # Common project-related keywords
        keywords = [
            "app", "application", "project", "system", "platform",
            "website", "web", "mobile", "desktop", "api", "service",
            "tool", "utility", "program", "software", "solution"
        ]
        
        # Technology-specific keywords
        tech_keywords = {
            "react": ["react", "component", "jsx", "hooks", "redux"],
            "android": ["android", "studio", "kotlin", "java", "gradle", "manifest"],
            "csharp": ["c#", "csharp", ".net", "dotnet", "visual studio", "cs"],
            "java": ["java", "spring", "maven", "gradle", "jdk", "jvm"],
            "swift": ["swift", "ios", "xcode", "uikit", "swiftui"],
            "kotlin": ["kotlin", "android", "jvm", "coroutines"],
            "go": ["go", "golang", "goroutine", "module"],
            "rust": ["rust", "cargo", "crate", "rustc"],
            "php": ["php", "laravel", "composer", "symfony"],
            "ruby": ["ruby", "rails", "gem", "bundler"],
            "typescript": ["typescript", "ts", "node", "npm", "yarn"]
        }
        
        request_lower = request.lower()
        
        # Find matching keywords
        for keyword in keywords:
            if keyword in request_lower:
                cursor.execute("""
                    INSERT OR REPLACE INTO project_keywords (project_type, keyword, weight)
                    VALUES (?, ?, 1.0)
                """, (project_type, keyword))
        
        # Find technology-specific keywords
        for tech, tech_keys in tech_keywords.items():
            if tech in request_lower:
                for key in tech_keys:
                    if key in request_lower:
                        cursor.execute("""
                            INSERT OR REPLACE INTO project_keywords (project_type, keyword, weight)
                            VALUES (?, ?, 1.5)
                        """, (project_type, key))
    
    def get_project_structure(self, project_request: str, technology: str) -> dict:
        """Get project structure based on request and technology"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Try to find matching project type
        project_type = self._detect_project_type(project_request, cursor)
        
        if project_type:
            cursor.execute("""
                SELECT structure_data FROM project_structures
                WHERE project_type = ? AND technology = ?
                ORDER BY usage_count DESC, success_rate DESC
                LIMIT 1
            """, (project_type, technology))
            
            result = cursor.fetchone()
            if result:
                structure = json.loads(result[0])
                conn.close()
                logger.info(f"Found learned structure: {project_type} ({technology})")
                return structure
        
        # Fallback to generic structure
        conn.close()
        return self._get_generic_structure(technology)
    
    def _detect_project_type(self, request: str, cursor) -> str:
        """Detect project type from request using learned keywords"""
        request_lower = request.lower()
        
        # Get all keywords and their weights
        cursor.execute("""
            SELECT project_type, keyword, weight FROM project_keywords
        """)
        
        keyword_matches = cursor.fetchall()
        
        # Score each project type
        scores = {}
        for project_type, keyword, weight in keyword_matches:
            if keyword in request_lower:
                if project_type not in scores:
                    scores[project_type] = 0
                scores[project_type] += weight
        
        # Return project type with highest score
        if scores:
            best_match = max(scores, key=scores.get)
            if scores[best_match] > 0.5:  # Minimum threshold
                return best_match
        
        return None
    
    def _get_generic_structure(self, technology: str) -> dict:
        """Get generic project structure for technology"""
        generic_structures = {
            "react": {
                "project_name": "ReactApp",
                "tech_stack": ["react", "javascript", "html"],
                "files_to_create": [
                    {"path": "package.json", "purpose": "React project configuration with dependencies"},
                    {"path": "public/index.html", "purpose": "HTML template for React app"},
                    {"path": "src/index.js", "purpose": "React app entry point"},
                    {"path": "src/App.js", "purpose": "Main React component"},
                    {"path": "src/App.css", "purpose": "App styling"},
                    {"path": "src/components/", "purpose": "React components directory"},
                    {"path": "README.md", "purpose": "Project documentation"}
                ]
            },
            "android": {
                "project_name": "AndroidApp",
                "tech_stack": ["android", "java", "kotlin"],
                "files_to_create": [
                    {"path": "app/build.gradle", "purpose": "Android app build configuration"},
                    {"path": "app/src/main/AndroidManifest.xml", "purpose": "Android app manifest"},
                    {"path": "app/src/main/java/com/example/MainActivity.java", "purpose": "Main activity"},
                    {"path": "app/src/main/res/layout/activity_main.xml", "purpose": "Main layout"},
                    {"path": "gradle.properties", "purpose": "Gradle properties"},
                    {"path": "README.md", "purpose": "Project documentation"}
                ]
            },
            "csharp": {
                "project_name": "CSharpApp",
                "tech_stack": ["c#", ".net"],
                "files_to_create": [
                    {"path": "Program.cs", "purpose": "Main C# program entry point"},
                    {"path": "CSharpApp.csproj", "purpose": "C# project file"},
                    {"path": "appsettings.json", "purpose": "Application settings"},
                    {"path": "Models/", "purpose": "Data models directory"},
                    {"path": "Controllers/", "purpose": "Controllers directory"},
                    {"path": "README.md", "purpose": "Project documentation"}
                ]
            },
            "java": {
                "project_name": "JavaApp",
                "tech_stack": ["java", "maven"],
                "files_to_create": [
                    {"path": "pom.xml", "purpose": "Maven project configuration"},
                    {"path": "src/main/java/com/example/App.java", "purpose": "Main Java application"},
                    {"path": "src/main/java/com/example/Main.java", "purpose": "Main class"},
                    {"path": "src/main/resources/", "purpose": "Resources directory"},
                    {"path": "src/test/java/", "purpose": "Test directory"},
                    {"path": "README.md", "purpose": "Project documentation"}
                ]
            },
            "swift": {
                "project_name": "SwiftApp",
                "tech_stack": ["swift", "ios"],
                "files_to_create": [
                    {"path": "Package.swift", "purpose": "Swift package configuration"},
                    {"path": "Sources/main.swift", "purpose": "Main Swift file"},
                    {"path": "Tests/", "purpose": "Test directory"},
                    {"path": "README.md", "purpose": "Project documentation"}
                ]
            },
            "kotlin": {
                "project_name": "KotlinApp",
                "tech_stack": ["kotlin", "jvm"],
                "files_to_create": [
                    {"path": "build.gradle.kts", "purpose": "Kotlin build configuration"},
                    {"path": "src/main/kotlin/Main.kt", "purpose": "Main Kotlin file"},
                    {"path": "src/test/kotlin/", "purpose": "Test directory"},
                    {"path": "README.md", "purpose": "Project documentation"}
                ]
            },
            "go": {
                "project_name": "GoApp",
                "tech_stack": ["go", "golang"],
                "files_to_create": [
                    {"path": "go.mod", "purpose": "Go module file"},
                    {"path": "main.go", "purpose": "Main Go application"},
                    {"path": "handlers/", "purpose": "Handler functions directory"},
                    {"path": "models/", "purpose": "Data models directory"},
                    {"path": "README.md", "purpose": "Project documentation"}
                ]
            },
            "rust": {
                "project_name": "RustApp",
                "tech_stack": ["rust", "cargo"],
                "files_to_create": [
                    {"path": "Cargo.toml", "purpose": "Rust project configuration"},
                    {"path": "src/main.rs", "purpose": "Main Rust file"},
                    {"path": "src/lib.rs", "purpose": "Library file"},
                    {"path": "tests/", "purpose": "Test directory"},
                    {"path": "README.md", "purpose": "Project documentation"}
                ]
            },
            "php": {
                "project_name": "PHPApp",
                "tech_stack": ["php", "composer"],
                "files_to_create": [
                    {"path": "composer.json", "purpose": "PHP dependencies"},
                    {"path": "index.php", "purpose": "Main PHP file"},
                    {"path": "config/", "purpose": "Configuration directory"},
                    {"path": "src/", "purpose": "Source code directory"},
                    {"path": "public/", "purpose": "Public files directory"},
                    {"path": "README.md", "purpose": "Project documentation"}
                ]
            },
            "ruby": {
                "project_name": "RubyApp",
                "tech_stack": ["ruby", "rails"],
                "files_to_create": [
                    {"path": "Gemfile", "purpose": "Ruby dependencies"},
                    {"path": "app.rb", "purpose": "Main Ruby application"},
                    {"path": "config/", "purpose": "Configuration directory"},
                    {"path": "lib/", "purpose": "Library directory"},
                    {"path": "README.md", "purpose": "Project documentation"}
                ]
            },
            "typescript": {
                "project_name": "TypeScriptApp",
                "tech_stack": ["typescript", "node"],
                "files_to_create": [
                    {"path": "package.json", "purpose": "Node.js project configuration"},
                    {"path": "tsconfig.json", "purpose": "TypeScript configuration"},
                    {"path": "src/index.ts", "purpose": "Main TypeScript file"},
                    {"path": "dist/", "purpose": "Compiled JavaScript directory"},
                    {"path": "README.md", "purpose": "Project documentation"}
                ]
            }
        }
        
        return generic_structures.get(technology, {
            "project_name": "Project",
            "tech_stack": [technology],
            "files_to_create": [
                {"path": "main." + self._get_extension(technology), "purpose": f"Main {technology} file"},
                {"path": "README.md", "purpose": "Project documentation"}
            ]
        })
    
    def _get_extension(self, technology: str) -> str:
        """Get file extension for technology"""
        extensions = {
            "react": "js",
            "android": "java",
            "csharp": "cs",
            "java": "java",
            "swift": "swift",
            "kotlin": "kt",
            "go": "go",
            "rust": "rs",
            "php": "php",
            "ruby": "rb",
            "typescript": "ts"
        }
        return extensions.get(technology, "txt")
    
    def update_success_rate(self, project_type: str, technology: str, success: bool):
        """Update success rate for a project structure"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT success_rate, usage_count FROM project_structures
            WHERE project_type = ? AND technology = ?
        """, (project_type, technology))
        
        result = cursor.fetchone()
        if result:
            current_rate, count = result
            # Calculate new success rate
            new_rate = ((current_rate * (count - 1)) + (1.0 if success else 0.0)) / count
            
            cursor.execute("""
                UPDATE project_structures
                SET success_rate = ?
                WHERE project_type = ? AND technology = ?
            """, (new_rate, project_type, technology))
            
            conn.commit()
        
        conn.close()
    
    def get_all_learned_structures(self) -> list:
        """Get all learned project structures"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT project_type, technology, structure_data, usage_count, success_rate
            FROM project_structures
            ORDER BY usage_count DESC, success_rate DESC
        """)
        
        results = cursor.fetchall()
        conn.close()
        
        return [
            {
                "project_type": row[0],
                "technology": row[1],
                "structure_data": json.loads(row[2]),
                "usage_count": row[3],
                "success_rate": row[4]
            }
            for row in results
        ]
    
    def clear_memory(self):
        """Clear all learned project structures"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("DELETE FROM project_structures")
        cursor.execute("DELETE FROM project_keywords")
        
        conn.commit()
        conn.close()
        
        logger.info("Project memory cleared")
