# -- coding utf-8 --
import csv

def save_coordinates_to_csv(filename, coords_list)
    try
        with open(filename, 'wb') as f # 'wb' برای سازگاری با پایتون 2.7
            writer = csv.writer(f)
            # نوشتن سرتیتر
            writer.writerow(['longitude', 'latitude'])
            # نوشتن مختصات
            for lon, lat in coords_list
                writer.writerow([lon, lat])
        print(Successfully saved {} coordinates to {}.format(len(coords_list), filename))
    except Exception as e
        print(Error saving file {}.format(str(e)))

if __name__ == __main__
    # مختصات خودتان را اینجا وارد کنید (طول جغرافیایی، عرض جغرافیایی)
    # مثال [ [lon, lat], [lon, lat] ]
    my_data = [
        [51.3890, 35.6892], 
        [51.4000, 35.7000]
    ]
    
    save_coordinates_to_csv(my_coords.csv, my_data)