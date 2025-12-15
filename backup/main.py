import os
import shutil

def main():
    current_dir = os.getcwd()
    backup_dir = os.path.join(current_dir, 'backup')
    
    if not os.path.exists(backup_dir):
        os.makedirs(backup_dir)
    
    for file in os.listdir(current_dir):
        if file.endswith('.py'):
            shutil.copy(file, backup_dir)
    
    print("Backup completed.")

if __name__ == "__main__":
    main()