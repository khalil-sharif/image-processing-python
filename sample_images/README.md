# Sample Images

Drop test images here (JPEG/PNG/WebP). They are used by the integration tests
and the examples in the top-level README.

Generate a quick synthetic sample without any external assets:

```bash
python -c "from PIL import Image, ImageDraw; \
img=Image.new('RGB',(640,480),(40,90,160)); d=ImageDraw.Draw(img); \
d.ellipse([180,120,460,360],fill=(240,200,60)); img.save('sample_images/demo.png')"
```
