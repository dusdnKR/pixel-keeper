import asyncio
import json
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from test_restore import artwork, pdf_with


def test_stdio_tools_and_path_boundary(tmp_path):
    im=artwork(); im.save(tmp_path/'original.png')
    pdf_with(tmp_path/'export.pdf',im.resize((300,200)))

    async def run():
        params=StdioServerParameters(command=sys.executable,args=['-m','pixelkeeper.server','--root',str(tmp_path)])
        async with stdio_client(params) as (read,write):
            async with ClientSession(read,write) as client:
                await client.initialize()
                listing=await client.list_tools()
                assert {t.name for t in listing.tools}=={'inspect_pdf','restore_pdf','convert_docx','convert_document'}
                response=await client.call_tool('inspect_pdf',{'pdf':'export.pdf','source':'original.png'})
                assert not response.isError
                assert 'would_restore' in str(response)
                response=await client.call_tool('restore_pdf',{'pdf':'export.pdf','source':'original.png','output':'restored.pdf'})
                assert not response.isError
                assert (tmp_path/'restored.pdf').exists()
                response=await client.call_tool('restore_pdf',{'pdf':'export.pdf','source':'original.png','output':'restored.pdf'})
                assert response.isError
                response=await client.call_tool('inspect_pdf',{'pdf':'../outside.pdf','source':'original.png'})
                assert response.isError
    asyncio.run(run())
