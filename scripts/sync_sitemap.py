import os
from xml.dom import minidom

def generate_sitemap():
    base_url = "https://sigdelsushil.com.np/"
    root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    sitemap_path = os.path.join(root_dir, "sitemap.xml")
    
    # Files to include in the root
    root_files = [
        {"path": "index.html", "loc": base_url},
        {"path": "index-ja.html", "loc": base_url + "index-ja.html"},
        {"path": "privacy-policy.html", "loc": base_url + "privacy-policy.html"},
        {"path": "terms-of-service.html", "loc": base_url + "terms-of-service.html"},
        {"path": "Sushil_Sigdel.pdf", "loc": base_url + "Sushil_Sigdel.pdf"},
        {"path": "Sushil_Sigdel_jp.pdf", "loc": base_url + "Sushil_Sigdel_jp.pdf"},
    ]
    
    blog_dir = os.path.join(root_dir, "blog")
    blog_urls = []
    
    if os.path.exists(blog_dir):
        for file in os.listdir(blog_dir):
            if file.endswith(".html"):
                blog_urls.append({
                    "loc": base_url + "blog/" + file
                })
    
    # Sort blog URLs for consistency
    blog_urls.sort(key=lambda x: x['loc'])
    
    # Create the XML structure
    urlset = minidom.Document().createElement('urlset')
    urlset.setAttribute('xmlns', 'http://www.sitemaps.org/schemas/sitemap/0.9')
    
    doc = minidom.Document()
    doc.appendChild(urlset)
    
    def add_url(url_data):
        url_node = doc.createElement('url')
        
        loc_node = doc.createElement('loc')
        loc_node.appendChild(doc.createTextNode(url_data['loc']))
        url_node.appendChild(loc_node)
        
        urlset.appendChild(url_node)

    for root_file in root_files:
        if os.path.exists(os.path.join(root_dir, root_file['path'])):
            add_url(root_file)
            
    for blog_url in blog_urls:
        add_url(blog_url)
        
    xml_str = doc.toprettyxml(indent="  ", encoding="UTF-8")
    
    with open(sitemap_path, "wb") as f:
        f.write(xml_str)
    
    print(f"Successfully generated sitemap with {len(root_files) + len(blog_urls)} URLs at {sitemap_path}")

if __name__ == "__main__":
    generate_sitemap()
