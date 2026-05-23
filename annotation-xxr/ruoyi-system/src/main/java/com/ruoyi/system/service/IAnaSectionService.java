package com.ruoyi.system.service;

import java.util.List;

import com.baomidou.mybatisplus.extension.service.IService;
import com.ruoyi.system.domain.AnaSection;


public interface IAnaSectionService extends IService<AnaSection>
{
    /**
     * 查询切片
     * 
     * @param id 切片主键
     * @return 切片
     */
    public AnaSection selectAnaSectionById(Long id);

    /**
     * 查询切片列表
     * 
     * @param anaSection 切片
     * @return 切片集合
     */
    public List<AnaSection> selectAnaSectionList(AnaSection anaSection);

    /**
     * 新增切片
     * 
     * @param anaSection 切片
     * @return 结果
     */
    public int insertAnaSection(AnaSection anaSection);

    /**
     * 修改切片
     * 
     * @param anaSection 切片
     * @return 结果
     */
    public int updateAnaSection(AnaSection anaSection);

    /**
     * 批量删除切片
     * 
     * @param ids 需要删除的切片主键集合
     * @return 结果
     */
    public int deleteAnaSectionByIds(Long[] ids);

    /**
     * 删除切片信息
     * 
     * @param id 切片主键
     * @return 结果
     */
    public int deleteAnaSectionById(Long id);

    List<AnaSection> getList(Long patientId);
}
